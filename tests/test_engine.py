import unittest
from datetime import date

from llm_param_fix import ParamError, normalize
from llm_param_fix.engine import PROVIDERS, load_rules
from llm_param_fix.models import canonical


class Models(unittest.TestCase):
    def test_canonical(self):
        for given, expected in {
            "gpt-5-2025-08-07": "gpt-5",
            "openai/gpt-6-astra": "gpt-6-astra",
            "anthropic/claude-opus-4.7": "claude-opus-4-7",
            "us.anthropic.claude-haiku-4-5-20251001-v1:0": "claude-haiku-4-5",
            "models/gemini-2.5-flash": "gemini-2.5-flash",
        }.items():
            self.assertEqual(canonical(given), expected)


class Rules(unittest.TestCase):
    def test_every_rule_is_complete(self):
        ids = [rule["id"] for rule in load_rules()]
        self.assertEqual(len(ids), len(set(ids)))
        for rule in load_rules():
            self.assertIn(rule["provider"], PROVIDERS)
            self.assertIn(rule["action"], ("rename", "drop", "set", "block"))
            self.assertTrue(rule["source"].startswith("https://"))
            date.fromisoformat(rule["verified"])


class Normalize(unittest.TestCase):
    def fix(self, provider, model, params, **options):
        return normalize(provider, model, params, **options).params

    def test_openai_reasoning_model(self):
        given = {"max_tokens": 5, "temperature": 0.2}
        self.assertEqual(self.fix("openai", "gpt-6-astra", given), {"max_completion_tokens": 5})
        self.assertEqual(given, {"max_tokens": 5, "temperature": 0.2})

    def test_temperature_stays_with_effort_none(self):
        params = {"reasoning_effort": "none", "temperature": 0}
        self.assertEqual(self.fix("openai", "gpt-6.1-terra", params), params)

    def test_effort_none_becomes_low_then_temperature_goes(self):
        params = {"reasoning": {"effort": "none"}, "temperature": 0}
        self.assertEqual(
            self.fix("openai", "gpt-6-astra", params, api="responses"), {"reasoning": {"effort": "low"}}
        )

    def test_cache_retention(self):
        self.assertEqual(
            self.fix("openai", "gpt-6-luna", {"prompt_cache_retention": "24h"}),
            {"prompt_cache_options": {"ttl": "30m"}},
        )

    def test_claude(self):
        params = {"temperature": 1, "top_k": 5, "thinking": {"type": "enabled", "budget_tokens": 9}}
        self.assertEqual(self.fix("anthropic", "claude-opus-4-7", params), {"thinking": {"type": "adaptive"}})
        both = {"temperature": 1, "top_p": 0.5}
        self.assertEqual(self.fix("anthropic", "claude-haiku-4-5", both), {"temperature": 1})
        self.assertEqual(self.fix("anthropic", "claude-haiku-4-5", {"top_p": 0.5}), {"top_p": 0.5})

    def test_gemini_drops_empty_parents(self):
        params = {"generationConfig": {"thinkingConfig": {"thinkingLevel": "low"}}}
        self.assertEqual(self.fix("gemini", "gemini-2.5-pro", params), {})

    def test_block_and_strict(self):
        with self.assertRaises(ParamError):
            self.fix("anthropic", "claude-opus-5-5", {"tool_choice": {"type": "any"}})
        with self.assertRaises(ParamError):
            self.fix("openai", "o3", {"max_tokens": 1}, strict=True)

    def test_unknown_model_and_alias(self):
        self.assertEqual(self.fix("openai", "my-deploy", {"max_tokens": 1}), {"max_tokens": 1})
        self.assertEqual(
            self.fix("openai", "my-deploy", {"max_tokens": 1}, as_model="o3"), {"max_completion_tokens": 1}
        )


if __name__ == "__main__":
    unittest.main()
