"""Read terminal Windows measurement counts from the CDK result bucket."""
import json
import subprocess
import time


def wait_for_partitions(bucket, region, expected, timeout=24 * 3600):
    """Each host publishes this only after committing its last repetition receipt."""
    pending = set(expected)
    deadline = time.monotonic() + timeout
    while pending:
        listing = subprocess.check_output([
            "aws", "--region", region, "s3api", "list-objects-v2", "--bucket", bucket,
            "--prefix", "native-qualification/", "--query", "Contents[].Key", "--output", "json",
        ])
        keys = set(json.loads(listing) or [])
        for partition in sorted(pending):
            prefix = "native-qualification/" + ("" if partition == "all" else partition + "/")
            key = prefix + "measurement-status.json"
            if key not in keys:
                continue
            raw = subprocess.check_output(["aws", "--region", region, "s3", "cp", f"s3://{bucket}/{key}", "-"])
            status = json.loads(raw.decode("utf-8-sig"))
            if (status["status"] != "completed" or status["partition"] != partition
                    or status["accepted"] != expected[partition]):
                raise RuntimeError(f"Incomplete {bucket}/{partition}: {status}")
            pending.remove(partition)
        if pending:
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Missing terminal receipts in {bucket}: {sorted(pending)}")
            time.sleep(30)


def resume_partitions(outputs, quotas, region):
    """Explicit operator resume on the original host, using CDK's frozen assignment."""
    from concurrent.futures import ThreadPoolExecutor

    def aws(*args):
        return subprocess.check_output(["aws", "--region", region, *args], text=True)

    def resume(item):
        index, partition = item
        bucket = outputs["DataBucketName"]
        key = "native-qualification/" + ("" if partition == "all" else partition + "/") + "measurement-status.json"
        listed = json.loads(aws("s3api", "list-objects-v2", "--bucket", bucket, "--prefix", key))
        if listed.get("KeyCount"):
            status = json.loads(aws("s3", "cp", f"s3://{bucket}/{key}", "-").lstrip("\ufeff"))
            if status["status"] == "completed" and status["accepted"] == quotas[partition]:
                return
        instance = outputs["WindowsInstanceId" + (f"{index:02}" if index > 1 else "")]
        state = aws("ec2", "describe-instances", "--instance-ids", instance, "--query",
                    "Reservations[0].Instances[0].State.Name", "--output", "text").strip()
        if state == "stopped":
            aws("ec2", "start-instances", "--instance-ids", instance)
        aws("ec2", "wait", "instance-status-ok", "--instance-ids", instance)
        params = json.dumps({"commands": [r"$assignment = Import-Clixml C:\lab\native-qualification\assignment.xml",
                                         r"& C:\lab\run-windows-qualification.ps1 @assignment -Resume"], "executionTimeout": ["86400"]})
        cmd = json.loads(aws("ssm", "send-command", "--instance-ids", instance, "--document-name",
                            "AWS-RunPowerShellScript", "--parameters", params))["Command"]["CommandId"]
        while True:
            data = json.loads(aws("ssm", "list-command-invocations", "--command-id", cmd))["CommandInvocations"]
            if data and data[0]["Status"] == "Success":
                return
            if data and data[0]["Status"] not in ("Pending", "Delayed", "InProgress"):
                raise RuntimeError(f"{partition} resume {cmd}: {data[0]['Status']}")
            time.sleep(30)

    with ThreadPoolExecutor(max_workers=len(quotas)) as pool:
        list(pool.map(resume, enumerate(quotas, 1)))
