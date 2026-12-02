## What

<!-- One paragraph. The behaviour that now exists, not the files you touched. -->

## Why

<!-- Link the issue. What problem does this solve in the product? Why now? -->

## How

<!-- The decisions you made and the alternatives you rejected: the data model, the status codes,
     the failure modes. This is the section a reviewer reads first. -->

## Open question

<!-- Something you are not sure about. Give the reviewer something to argue with. -->

## Checklist

- [ ] Contract/test written before the implementation
- [ ] `make ci` green locally (and `npm run typecheck && npm test` for frontend changes)
- [ ] Migration included if the schema changed
- [ ] Failure mode considered (DB down, LLM down, bad input)
- [ ] `docs/api-coverage.md` updated if an endpoint gained a caller or a flow
