<p align="center">
  <a href="https://github.com/betcode-org">
    <img src="docs/images/logo-full.png" title="betcode-org">
  </a>
</p>

# tote

Lightweight pythonic wrapper for [tote](https://developers.services.tote.co.uk/getting-started/introduction/)

[join betcode slack group](https://join.slack.com/t/betcode-org/shared_invite/zt-2uer9n451-w1QOehxDcG_JXqQfjoMvQA)

Currently tested on Python 3.9, 3.10, 3.11, 3.12, 3.13 and 3.14.

# installation

```bash
$ pip install tote-betting
```


Usage

```python
from tote import HubClient

client = HubClient(username="test@test.co.uk", api_key="api_key")
print(client.customer())
```
