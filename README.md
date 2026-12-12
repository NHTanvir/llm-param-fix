# llm-param-fix

`llm-param-fix` is a Python library that rewrites the request parameters an OpenAI, Claude or Gemini model would reject.

A model upgrade can break a request that worked yesterday:

- `Unsupported parameter: 'max_tokens' is not supported with this model. Use 'max_completion_tokens' instead.`
- `'temperature' is deprecated for this model.`
- `"thinking.type.enabled" is not supported for this model.`

The fixes are small renames and drops, but they are spread over many migration guides. This library keeps them in one data file, with a source link and a check date on every rule.

## Install

```bash
pip install git+https://github.com/NHTanvir/llm-param-fix
```

Python 3.11+, no dependencies.

## Use it in code

```python
from llm_param_fix import normalize

result = normalize("openai", "gpt-6-astra", {"max_tokens": 500, "temperature": 0.2})
result.params    # {"max_completion_tokens": 500}
for change in result.changes:
    print(change)   # what changed, why, and the docs page
```

- Your input is never modified.
- `strict=True` raises `ParamError` instead of changing anything. Good for tests.
- Some settings have no faithful replacement. Those always raise `ParamError`.
- An unknown model changes nothing.
- For Azure deployment names, pass the real model: `as_model="gpt-6-astra"`.
- For the OpenAI Responses API, pass `api="responses"`.

## Use it from the shell

```bash
llm-param-fix check request.json --provider openai          # what would be rejected
llm-param-fix check request.json --provider openai --json   # print the fixed request
llm-param-fix diff --provider anthropic --from claude-opus-4-5 --to claude-opus-4-7
llm-param-fix rules --provider gemini --model gemini-4-carbon
```

Exit codes of `check`: `0` nothing to change, `1` changes needed, `2` bad input, `3` no safe fix.

## Add or correct a rule

Rules live in [`rules.json`](src/llm_param_fix/data/rules.json). Each one needs a docs link in `source` and the day you checked it in `verified`.

## License

MIT
