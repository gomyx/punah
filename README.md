# punah

I wrote punah after the third time brace strip in UUIDs and IDs broke a release; it is one TypeScript file.

punah - brace strip for UUIDs and IDs, in TypeScript

## More docs

- [Usage](./USAGE.md)
- [Design](./DESIGN.md)

## Getting it

```sh
npm install github:gomyx/punah
```

Single file, standard library only. Works on Node 20 or newer.

## Running it

```sh
npx punah sample.uuid
```

From code:

```ts
import { run } from "./index";

process.exitCode = run(["--write", "sample.uuid"]);
```

Exit codes: 0 clean, 1 findings, 2 unreadable input.

## Flags

| Option | Effect |
|---|---|
| `-` | read from stdin |
| `--fail-fast` | stop at the first finding |
| `--limit N` | inspect at most N identifiers |

## Motivation

The short version: some systems store UUIDs with braces or without hyphens. Also, the nil UUID (all zeros) often slips through validation.

## What it catches

- Uppercase and lowercase hex forms denote the same UUID.
- UUID version 7 is time-ordered, version 4 is random.
- Byte order of UUIDs differs in some Microsoft formats.

## Questions

**Will it modify my UUIDs and IDs?**
No. `--write` creates a separate file and leaves the original alone.

**Does it work in pipelines?**
That is the main use. Check the exit code, or parse the ndjson.

**Why one file?**
So it can be vendored into a repo and reviewed in a few minutes.

**How big can inputs be?**
Inputs are processed identifier by identifier, so size is bounded by disk, not memory.


## Helping out

Patches with a fixture are easy to merge.

## Notes on UUIDs and IDs

Some systems store UUIDs with braces or without hyphens. The nil UUID (all zeros) often slips through validation. Uppercase and lowercase hex forms denote the same UUID. UUID version 7 is time-ordered, version 4 is random. Byte order of UUIDs differs in some Microsoft formats. ULIDs use Crockford base32 and sort lexically by time.

## Sample output

```
punah [pass] identifier #1: some systems store UUIDs with braces or without hyphens
punah [repair] identifier #2: the nil UUID (all zeros) often slips through validation
punah [note] identifier #3: uppercase and lowercase hex forms denote the same UUID
punah [pass] identifier #4: UUID version 7 is time-ordered, version 4 is random
```

## Tests

Each rule has a fixture under tests/ and an expected report; the runner diffs them exactly. A fixed bug gets a new fixture.

## Choices made

Flags only, no config file. Strict by default, with flags to loosen. Findings go to stdout, diagnostics to stderr.

## History

- main: work in progress.
