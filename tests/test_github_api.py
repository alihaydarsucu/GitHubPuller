import base64
import os
import subprocess
import unittest
from unittest import mock

from src.github_api import git_env

KEY = "http.https://github.com/.extraheader"


def git_config(env, key):
    result = subprocess.run(
        ["git", "config", "--get", key], capture_output=True, text=True, env=env
    )
    return result.stdout.strip()


class GitEnvTest(unittest.TestCase):
    def test_token_reaches_git_as_header(self):
        header = git_config(git_env("secret"), KEY)
        scheme, _, value = header.rpartition(" ")
        self.assertEqual(scheme, "Authorization: Basic")
        self.assertEqual(base64.b64decode(value), b"x-access-token:secret")

    def test_no_token_sends_no_header(self):
        self.assertEqual(git_config(git_env(), KEY), "")

    def test_existing_env_config_is_kept(self):
        existing = {
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "user.name",
            "GIT_CONFIG_VALUE_0": "Someone",
        }
        with mock.patch.dict(os.environ, existing):
            env = git_env("secret")
        self.assertEqual(git_config(env, "user.name"), "Someone")
        self.assertTrue(git_config(env, KEY))


if __name__ == "__main__":
    unittest.main()
