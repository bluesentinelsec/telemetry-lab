#!/usr/bin/env bash
# Hands-off Linux campaign queue, started by telemetry-lab-campaign.service.
#
#   stage  -> verify the frozen release bundle, build the pinned Falco collector fix and
#             the constant composite image, and record a host inventory for that bundle
#   run    -> TTP primitives, then TTP composites, each to N accepted repetitions per
#             build x case x mode with the runner's bounded replacement policy
#   archive-> each cohort's evidence goes to the permanent archive bucket with SHA-256
#   done   -> publish a done receipt; optionally power the host off (the stack stays)
#
# Every step is idempotent. After a reboot or crash the service restarts here and the
# runner resumes from its durable attempt ledger; accepted measurements are never repeated.
set -euo pipefail
HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
CONFIG=${CAMPAIGN_CONFIG:-/etc/telemetry-lab/campaign.json}
ROOT=${CAMPAIGN_ROOT:-/opt/campaign}
# One pass is a full runner invocation (up to nine attempts per slot). Unresolved slots
# get fresh retry budgets in later passes; integrity aborts are never retried blindly.
MAX_PASSES=${CAMPAIGN_MAX_PASSES:-3}

cfg() { python3 - "$CONFIG" "$@" <<'PY'
import json, sys
value = json.load(open(sys.argv[1]))
for key in sys.argv[2:]:
    value = value[key]
print(str(value).lower() if isinstance(value, bool) else value)
PY
}
# In a host pool every host runs its own share of the repetitions, in its own randomized
# order, and archives under its own folder (see CampaignHost in the CDK stack).
HOST_CONFIG=${CAMPAIGN_HOST_CONFIG:-/etc/telemetry-lab/host.json}
host() { CONFIG=$HOST_CONFIG cfg "$@"; }
BUCKET=$(cfg bucket)
REGION=$(cfg region)
if [ -f "$HOST_CONFIG" ]; then
  HOST_ID=$(host id); PREFIX="$(cfg prefix)/$(host path)"; REPS=$(host repetitions); SEED=$(host seed)
else
  HOST_ID=linux; PREFIX="$(cfg prefix)/linux"; REPS=$(cfg repetitions); SEED=$(cfg seed)
fi
BUNDLE_KEY=$(cfg linux key)
BUNDLE_SHA=$(cfg linux sha256)
STOP_WHEN_DONE=$(cfg stop_when_done)
export AWS_DEFAULT_REGION=$REGION PYTHONDONTWRITEBYTECODE=1

mkdir -p "$ROOT/state" "$ROOT/evidence" "$ROOT/logs"
cd "$ROOT"
exec 9>/run/telemetry-lab-campaign.lock
flock -n 9 || { echo 'Campaign queue already running'; exit 0; }
# First boot: provisioning (Falco, Docker, tools) is still running in cloud-final. Later boots
# return at once. Recoverable cloud-init warnings exit non-zero; staging verifies what it needs.
cloud-init status --wait >/dev/null 2>&1 || true
[ -f state/started ] || date -u +%Y-%m-%dT%H:%M:%SZ > state/started
rm -f state/error

log() { echo "$(date -u +%FT%TZ) $*" | tee -a logs/queue.log; }
s3() { aws s3 "$@" --only-show-errors; }

publish() {  # publish <phase>: heartbeat for `campaign.py status`
  echo "$1" > state/phase
  python3 "$HERE/campaign_status.py" linux "$ROOT" "$1" --output status.json &&
    s3 cp status.json "s3://$BUCKET/$PREFIX/status.json" || true
}
heartbeat() { while sleep 300; do publish "$(cat state/phase 2>/dev/null || echo running)"; done; }
heartbeat & HEARTBEAT=$!
trap 'kill $HEARTBEAT 2>/dev/null || true' EXIT
fail() { log "ERROR: $*"; echo "$*" > state/error; publish failed; exit 1; }

upload_verified() {  # upload_verified <local file> <key under the Linux prefix>
  s3 cp "$1" "s3://$BUCKET/$PREFIX/$2"
  local remote
  remote=$(aws s3api head-object --bucket "$BUCKET" --key "$PREFIX/$2" --query ContentLength --output text)
  [ "$remote" = "$(stat -c %s "$1")" ] || fail "Archive size mismatch for $2"
}

stage() {
  if [ -f state/staged ] && [ "$(cat state/staged)" = "$BUNDLE_SHA" ] && [ -d bundle ]; then return; fi
  publish staging
  log "Staging bundle s3://$BUCKET/$BUNDLE_KEY"
  s3 cp "s3://$BUCKET/$BUNDLE_KEY" bundle.tar.gz
  echo "$BUNDLE_SHA  bundle.tar.gz" | sha256sum -c - || fail 'Release bundle digest mismatch'
  rm -rf release bundle image && mkdir release
  tar -xzf bundle.tar.gz -C release
  local extracted
  extracted=$(find release -mindepth 1 -maxdepth 1 -type d -name 'telemetry-lab-*-linux' | head -1)
  [ -n "$extracted" ] || fail 'Bundle has no telemetry-lab-*-linux directory'
  ln -sfn "$ROOT/$extracted" bundle
  apt-get -o DPkg::Lock::Timeout=600 update -qq
  DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=600 install -y --no-install-recommends \
    python3-yaml > logs/dependencies.log 2>&1 || fail 'Dependency installation failed'
  # Verify every released byte, restore executable bits, and lay out the composite image.
  python3 - <<'PY' || fail 'Bundle verification failed'
import hashlib, json, shutil
from pathlib import Path
b = Path('bundle')
expected = json.loads((b/'files.sha256.json').read_text())
for name, digest in expected.items():
    p = b/name
    assert hashlib.sha256(p.read_bytes()).hexdigest() == digest, name
    if p.read_bytes()[:4] == b'\x7fELF':
        p.chmod(0o755)
image = Path('image'); image.mkdir()
for cfg in json.loads((b/'manifest.json').read_text())['composite_configs']:
    shutil.copytree(b/'ttp-composite'/cfg, image/cfg, dirs_exist_ok=True)
shutil.copy2(b/'ttp-composite/linux-c-glibc/falco_helper', image/'helper')
shutil.copy2(b/'ttp-composite/coverage/Dockerfile', image/'Dockerfile')
shutil.copytree(b/'ttp-composite/coverage/fixtures', image/'fixtures')
PY
  log 'Building the pinned Falco collector fix (several minutes on first boot)'
  FALCO_BIN=$(bash bundle/ttp-composite/coverage/falco-health-fix/install.sh 2> logs/falco-build.log) ||
    fail 'Falco collector build failed; see logs/falco-build.log'
  echo "$FALCO_BIN" > state/falco-bin
  docker build -t lab-falco-coverage:local image > logs/image-build.log 2>&1 || fail 'Composite image build failed'
  # A volume made from a baked image loads its blocks from the snapshot on first read, which
  # is slow enough to outlast the runner's 60 second command limit. Read every image once.
  log 'Reading the container images once'
  docker save $(docker image ls -q | sort -u) > /dev/null || fail 'Container images are unreadable'
  # The inventory names the release from its extracted directory, so pass the real path.
  # It stays fixed for the whole campaign because the runner's resume check includes it.
  bash /opt/lab/inventory-self.sh "$ROOT/inventory.json" "$ROOT/$extracted" "$ROOT/bundle.tar.gz" > logs/inventory.log 2>&1 ||
    fail 'Host inventory failed'
  echo "$BUNDLE_SHA" > state/staged
  log 'Staging complete'
}

setup_detector() {  # The transient collector unit does not survive a reboot: start it each time.
  FALCO_BIN=$(cat state/falco-bin) bash bundle/ttp-composite/coverage/setup-detector.sh > logs/falco-setup.log 2>&1 ||
    fail 'Falco collector setup failed; see logs/falco-setup.log'
  mkdir -p setup
  cp "$(dirname "$(cat state/falco-bin)")/../receipt.json" setup/falco-receipt.json 2>/dev/null || true
  cp /var/lib/telemetry-lab/miner-dns-fixture.json setup/ 2>/dev/null || true
  docker image inspect lab-falco-coverage:local > setup/image.json
  docker run --rm --network none lab-falco-coverage:local dpkg-query -W > setup/container-packages.txt
  dpkg-query -W > setup/packages.txt
  uname -a > setup/kernel.txt
  cp inventory.json setup/inventory.json
  # A second inventory records the running (patched) collector used by the composites.
  bash /opt/lab/inventory-self.sh "$ROOT/setup/inventory-composites.json" "$(readlink -f bundle)" "$ROOT/bundle.tar.gz" \
    >> logs/inventory.log 2>&1 || true
  for f in setup/*; do upload_verified "$f" "setup/$(basename "$f")"; done
}

summary_field() { python3 -c 'import json,sys; v=json.load(open(sys.argv[1])).get(sys.argv[2]); print("" if v is None else v)' "$1" "$2"; }

run_cohort() {  # run_cohort <cohort> [runner args...]
  local cohort=$1; shift
  local out="evidence/$cohort"
  [ -f "state/$cohort.done" ] && return 0
  publish "$cohort"
  local pass
  for pass in $(seq 1 "$MAX_PASSES"); do
    local resume=() rc=0
    [ -f "$out/plan.json" ] && resume=(--resume)
    touch "state/$cohort.pass-$(date -u +%Y%m%dT%H%M%SZ)"
    log "$cohort pass $pass ${resume[*]}"
    python3 bundle/experiment/run.py bundle "$out" --cohort "$cohort" --repetitions "$REPS" --seed "$SEED" \
      --host-id "$HOST_ID" --inventory inventory.json "$@" "${resume[@]}" >> "logs/$cohort.log" 2>&1 || rc=$?
    [ -f "$out/summary.json" ] || fail "$cohort runner exited $rc without a summary"
    [ "$(summary_field "$out/summary.json" complete)" = True ] && break
    if [ -n "$(summary_field "$out/summary.json" aborted)" ]; then
      log "$cohort aborted: $(summary_field "$out/summary.json" aborted); not retrying automatically"
      break
    fi
  done
  publish archiving
  log "Archiving $cohort"
  tar -czf "$cohort.tgz" -C "$ROOT" "evidence/$cohort" "logs/$cohort.log"
  sha256sum "$cohort.tgz" | sed "s#  .*#  raw.tgz#" > "$cohort.tgz.sha256"
  upload_verified "$cohort.tgz" "$cohort/raw.tgz"
  upload_verified "$cohort.tgz.sha256" "$cohort/raw.tgz.sha256"
  upload_verified "$out/summary.json" "$cohort/summary.json"
  upload_verified "logs/$cohort.log" "$cohort/runner.log"
  rm -f "$cohort.tgz"
  touch "state/$cohort.done"
}

stage
log 'Linux primitives'
run_cohort primitives
if [ ! -f state/composites.done ]; then
  # Containers left by measurements a reboot interrupted; those attempts are retried.
  stale=$(docker ps -aq)
  if [ -n "$stale" ]; then
    log "Removing $(echo "$stale" | wc -l) containers left by an interrupted run"
    docker rm -f $stale >/dev/null
  fi
  setup_detector
fi
log 'Linux composites'
run_cohort composites --batch-size 16
publish done
cp status.json done.json
upload_verified done.json done.json
log "Campaign queue finished: complete=$(summary_field done.json complete)"
stop=false
if [ "$STOP_WHEN_DONE" = true ] && [ ! -f state/stopped-once ]; then
  touch state/stopped-once
  log 'Stopping this instance; the stack and its volumes remain until you destroy them'
  stop=true
fi
# Upload the queue log last so the archived copy is complete.
upload_verified logs/queue.log queue.log
if [ "$stop" = true ]; then systemctl --no-block poweroff; fi
