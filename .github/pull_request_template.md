## What

<!-- One paragraph. The behaviour that now exists, not the files you touched. -->

## Why

<!-- Link the issue. What problem does this solve in the product? Why now? -->

## How

<!-- The decisions you made and the alternatives you rejected. This section is what an
     interviewer would ask about, so write it as if they will read it. -->

## What I learned

<!-- Honest. "Nothing" is a valid answer if the PR was mechanical. -->

## Open question

<!-- Something you are not sure about. Give the reviewer something to argue with. -->

## Checklist

- [ ] Contract/test written before the implementation
- [ ] `make ci` green locally
- [ ] Migration included if the schema changed
- [ ] Failure mode considered (DB down, LLM down, bad input)
- [ ] Entry added to `docs/learning-log.md`
