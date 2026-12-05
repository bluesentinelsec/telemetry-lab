package docker

import (
	"bytes"
	"context"
	"encoding/hex"
	"encoding/json"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"io"
	"net"
	"net/http"
)

const socket = "/var/run/docker.sock"

// HostConfig holds the container create request's host settings; field order matches the
// C reference's request body.
type HostConfig struct {
	NetworkMode string
	Privileged  bool     `json:",omitempty"`
	CapAdd      []string `json:",omitempty"`
	Binds       []string `json:",omitempty"`
}

// CreateRequest is the body of POST /containers/create.
type CreateRequest struct {
	Image      string
	Cmd        []string
	User       string `json:",omitempty"`
	HostConfig HostConfig
}

// The Docker Engine API over its Unix socket, through net/http's own client and transport.
var client = &http.Client{Transport: &http.Transport{
	DialContext: func(ctx context.Context, _, _ string) (net.Conn, error) {
		var dialer net.Dialer
		return dialer.DialContext(ctx, "unix", socket)
	},
}}

// One request to the Docker Engine API; checks the status code and returns the response body.
func request(method, path string, body any, want int) []byte {
	var payload io.Reader
	if body != nil {
		data, err := json.Marshal(body)
		fixture.Must(err)
		payload = bytes.NewReader(data)
	}
	req, err := http.NewRequest(method, "http://docker"+path, payload)
	fixture.Must(err)
	if body != nil {
		req.Header.Set("Content-Type", "application/json")
	}
	resp, err := client.Do(req)
	fixture.Must(err)
	defer resp.Body.Close()
	data, err := io.ReadAll(resp.Body)
	fixture.Must(err)
	fixture.Check(resp.StatusCode == want, method+" "+path+": "+resp.Status)
	return data
}

// Deploy a short-lived container from the given create request, wait for it to exit
// successfully, and remove it: the shape of an attacker with Docker socket access.
func Deploy(create CreateRequest) {
	var created struct{ Id string }
	fixture.Must(json.Unmarshal(request("POST", "/containers/create", create, http.StatusCreated), &created))
	_, err := hex.DecodeString(created.Id)
	fixture.Check(len(created.Id) == 64 && err == nil, "container id")
	request("POST", "/containers/"+created.Id+"/start", nil, http.StatusNoContent)
	var waited struct{ StatusCode *int }
	fixture.Must(json.Unmarshal(request("POST", "/containers/"+created.Id+"/wait", nil, http.StatusOK), &waited))
	fixture.Check(waited.StatusCode != nil && *waited.StatusCode == 0, "container exit status")
	request("DELETE", "/containers/"+created.Id+"?force=true", nil, http.StatusNoContent)
}
