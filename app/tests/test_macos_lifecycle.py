import unittest
from pathlib import Path
import importlib.util
from importlib.machinery import SourceFileLoader
import socket
import tempfile
import threading
from unittest.mock import patch


MAC_APP_SOURCE = Path(__file__).resolve().parents[1] / "macos" / "JARVISMac.swift"


class MacAppLifecycleTests(unittest.TestCase):
    def test_popover_shows_start_when_services_can_start(self):
        source = MAC_APP_SOURCE.read_text()
        button = source.split("            Button {\n                Task {", 1)[1].split("\n            HStack(spacing: 8)", 1)[0]

        self.assertIn("await services.start()", button)
        self.assertIn("await services.stop()", button)
        self.assertIn('services.canStop ? "Stop" : "Start"', button)
        self.assertIn(".disabled(!services.canStop && !services.canStart)", button)

    def test_stop_resets_state_needed_to_start_again(self):
        source = MAC_APP_SOURCE.read_text()
        stop_body = source.split("    func stop() async {", 1)[1].split("\n    func saveSettings()", 1)[0]

        self.assertIn("apiProcess = nil", stop_body)
        self.assertIn("mlxProcesses.removeAll()", stop_body)
        self.assertIn("serveProcess = nil", stop_body)
        self.assertIn("isRunning = false", stop_body)
        self.assertIn("isStopping = false", stop_body)

    def test_restart_control_is_user_scoped_and_reuses_managed_api_process(self):
        source = MAC_APP_SOURCE.read_text()
        restart = source.split("private func restartManagedAPI() async -> Bool {", 1)[1].split("\n    private func startRestartControlSocket()", 1)[0]
        self.assertIn("let process = apiProcess", restart)
        self.assertIn("process.terminate()", restart)
        self.assertIn("startAPI(python: python, root: root)", restart)
        self.assertIn("getpeereid(client, &euid, &egid)", source)
        self.assertIn("euid == getuid()", source)
        self.assertIn("chmod(path, 0o600)", source)
        self.assertIn("0o700", source)

    def test_cli_accepts_restart_api_and_uses_unix_socket(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "jarvisctl"
        spec = importlib.util.spec_from_loader("jarvisctl", SourceFileLoader("jarvisctl", str(script)))
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        with tempfile.TemporaryDirectory() as directory:
            socket_path = Path(directory) / "control.sock"
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
                server.bind(str(socket_path))
                server.listen(1)

                def respond():
                    connection, _ = server.accept()
                    with connection:
                        self.assertEqual(connection.recv(32), b"restart-api\n")
                        connection.sendall(b"OK\n")

                worker = threading.Thread(target=respond)
                worker.start()
                with patch.object(cli, "SOCKET_PATH", socket_path), patch("builtins.print"):
                    self.assertEqual(cli.main(["restart-api"]), 0)
                worker.join(timeout=2)
        self.assertEqual(cli.main(["stop"]), 2)


if __name__ == "__main__":
    unittest.main()
