# Contributing

Issues and pull requests are welcome, in English or Persian. This repository holds the clients,
examples, prompts and the skill. The platform itself is not developed here.

## Before a pull request
```bash
cd python && pip install -e ".[test]" && pytest
cd typescript && npm ci && npm test
```

- The clients keep no runtime dependencies (Python: `websockets` only for live events).
- A new example needs `part.json`, `picture.png`, a `README.md` with a prompt in both languages, and
  must build on the live platform (`python examples/build.py <folder> --picture`). Put the key sizes in
  parameters. If you generate `part.json`, commit the generator too.
- Check that your change carries no private link, token or personal data.

Contributions are accepted under the [MIT licence](LICENSE).
