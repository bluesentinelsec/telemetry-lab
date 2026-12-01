"""Serve one 24-byte hexadecimal echo per connection for the Windows network fixture."""
import re
import socketserver


class Challenge(socketserver.StreamRequestHandler):
    timeout = 5

    def handle(self):
        challenge = self.rfile.read(24)
        if re.fullmatch(b"[0-9a-f]{24}", challenge):
            self.wfile.write(challenge)


if __name__ == "__main__":
    with socketserver.TCPServer(("0.0.0.0", 8080), Challenge) as listener:
        listener.serve_forever()
