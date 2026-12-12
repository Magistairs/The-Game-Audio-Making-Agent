# Tests

| Kind | Used | Why | Command |
|---|---|---|---|
| Unit | yes | measurement, sheet check, licence manifest, score → MIDI, setup check, tool helper, process scripts | `python3 -m pytest -q -m "not functional"` |
| Integration | yes, inside unit | render pipeline with fakes for external tools | `python3 -m pytest -q -m "not functional"` |
| Real use tests | yes | an empty sample project: each process renders its output, which is measured against thresholds | `python3 -m pytest -q -m functional` |
| Screenshots or captures | no | audio; the measurement replaces them | none |
| UI tests | no | the plugin has no UI | none |

## When the full suite runs

Unit tests run on every PR (`toolchain.test`). Functional tests need the installed tools and
SoundFont, so the playtester and the human run them, not each PR. Listening is human, once
per PR that touches sound.
