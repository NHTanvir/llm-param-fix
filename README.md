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

## License

MIT
