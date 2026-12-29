# Map a code change to the docs pages it touches

## Steps

1. **List the changed names.** From the diff, collect every name a reader could see: routes and methods, request and
   response fields, CLI commands and flags, config keys, environment variables, settings labels, error codes, limits
   and default values.
2. **Search the docs for each name.** Search the docs folder, the README and any reference generated from code. Also
   search for the old name if something was renamed.
3. **Search for the behaviour, not only the name.** A page may describe "retries three times" without naming the
   constant. Search for the old value and for words describing the behaviour.
4. **Check generated references.** If an API reference is generated from a schema, check that the schema changed too.
5. **Write the map.**

```
CHANGE: <pull request or release>
NAMES: <list>
PAGES:
- <page> | <what mentions the change> | <update needed: yes/no> | <note>
NEW PAGES NEEDED: <list or "none">
NOT CONFIRMED: <behaviour you could not confirm in code or tests>
```

## Common misses

- Quickstarts that show the old default output.
- Error tables missing a new error code.
- Screenshots that show old labels.
- Example payloads with removed fields.
- Rate limits and quotas stated in more than one place.
- The README repeating a reference page that was updated.
