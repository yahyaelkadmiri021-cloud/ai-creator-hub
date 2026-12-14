import unittest

import autodev


class PathPolicyTests(unittest.TestCase):
    def test_allows_source_files(self):
        self.assertTrue(autodev.allowed_path("src/App.tsx"))
        self.assertTrue(autodev.allowed_path("docs/guide.md"))

    def test_blocks_secrets_and_generated_paths(self):
        self.assertFalse(autodev.allowed_path(".env"))
        self.assertFalse(autodev.allowed_path("src/.env.local"))
        self.assertFalse(autodev.allowed_path("node_modules/pkg/index.js"))
        self.assertFalse(autodev.allowed_path("../outside.py"))

    def test_patch_requires_git_diff_headers(self):
        with self.assertRaises(ValueError):
            autodev.validate_patch("not a git diff")

    def test_patch_blocks_secret_paths(self):
        patch = (
            "diff --git a/.env b/.env\n"
            "new file mode 100644\n"
            "--- /dev/null\n"
            "+++ b/.env\n"
            "@@ -0,0 +1 @@\n"
            "+TOKEN=example\n"
        )
        with self.assertRaises(ValueError):
            autodev.validate_patch(patch)


if __name__ == "__main__":
    unittest.main()
