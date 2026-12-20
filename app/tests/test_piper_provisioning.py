import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


SOURCE_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "provision_piper_model.sh"


class TestPiperProvisioning(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name) / "app"
        scripts = self.root / "scripts"
        scripts.mkdir(parents=True)
        self.script = scripts / SOURCE_SCRIPT.name
        shutil.copy2(SOURCE_SCRIPT, self.script)

        self.bin_dir = Path(self.temp_dir.name) / "bin"
        self.bin_dir.mkdir()
        self.curl_log = Path(self.temp_dir.name) / "curl.log"
        curl = self.bin_dir / "curl"
        curl.write_text(
            "#!/usr/bin/env python3\n"
            "import os, pathlib, sys\n"
            "args = sys.argv[1:]\n"
            "url = args[-1]\n"
            "output = pathlib.Path(args[args.index('--output') + 1])\n"
            "with open(os.environ['CURL_LOG'], 'a', encoding='utf-8') as log:\n"
            "    log.write(url + '\\n')\n"
            "if os.environ.get('FAIL_CONFIG') == '1' and url.endswith('.json'):\n"
            "    print('simulated download failure', file=sys.stderr)\n"
            "    sys.exit(22)\n"
            "output.write_bytes(b'{\"voice\":\"alan\"}' if url.endswith('.json') else b'onnx-model')\n",
            encoding="utf-8",
        )
        curl.chmod(0o755)
        self.model_dir = self.root / "models" / "piper"

    def tearDown(self):
        self.temp_dir.cleanup()

    def run_provisioner(self, *, fail_config=False):
        env = os.environ.copy()
        env["PATH"] = f"{self.bin_dir}:{env['PATH']}"
        env["CURL_LOG"] = str(self.curl_log)
        if fail_config:
            env["FAIL_CONFIG"] = "1"
        else:
            env.pop("FAIL_CONFIG", None)
        return subprocess.run(
            [str(self.script)],
            check=False,
            capture_output=True,
            text=True,
            env=env,
            timeout=10,
        )

    def test_downloads_both_model_files(self):
        result = self.run_provisioner()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            (self.model_dir / "en_GB-alan-medium.onnx").read_bytes(),
            b"onnx-model",
        )
        self.assertEqual(
            (self.model_dir / "en_GB-alan-medium.onnx.json").read_bytes(),
            b'{"voice":"alan"}',
        )
        self.assertEqual(len(self.curl_log.read_text().splitlines()), 2)

    def test_failed_second_download_does_not_install_partial_model(self):
        result = self.run_provisioner(fail_config=True)

        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.model_dir.exists())
        self.assertFalse((self.model_dir / "en_GB-alan-medium.onnx").exists())
        self.assertFalse((self.model_dir / "en_GB-alan-medium.onnx.json").exists())
        self.assertFalse(list(self.model_dir.glob(".en_GB-alan-medium.*")))

    def test_existing_files_are_preserved_without_downloading(self):
        self.model_dir.mkdir(parents=True)
        model = self.model_dir / "en_GB-alan-medium.onnx"
        config = self.model_dir / "en_GB-alan-medium.onnx.json"
        model.write_bytes(b"existing-model")
        config.write_bytes(b"existing-config")

        result = self.run_provisioner()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(model.read_bytes(), b"existing-model")
        self.assertEqual(config.read_bytes(), b"existing-config")
        self.assertFalse(self.curl_log.exists())


if __name__ == "__main__":
    unittest.main()
