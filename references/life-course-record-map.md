# Life-course record map (optional)

Optional aid for cases with many events and gaps. It extends the gap step of `source-strategy.md` §2: for each life event, ask which record the event could have created, where that record is now and whether it was searched. Small cases need only the existing registers and the working plan (`research-coordination.md`).

## 1. Principle

An unsearched expected record is the next search, not a conclusion. A search miss cannot establish that an event did not happen (Essential rule 10). It becomes evidence only under the conditions in "Negative findings" of `evidence-protocol.md`.

## 2. Keep the map

Keep the map as a section of the working plan (for example `research-state.md`) or as an optional `life-course-map.csv` in the case directory. The audit script does not check it. Suggested columns:

```
person_id,event,approx_date,place_as_written,jurisdiction_at_date,possible_record_types,custodian,access_route,status,search_ids,artifact_ids,next_step
```

- `event`: birth, baptism, marriage, birth of each child, military or labour service, deportation, migration, naturalization, employment, death, burial, later administrative trace such as an admission or pension file that names the person.
- `jurisdiction_at_date`: as of the event (`ex-ussr-locale-guide.md`).
- `possible_record_types`: from `source-strategy.md` §12 and the regional guides.
- `status`: `not-searched` until a search starts; afterwards use the `search-log.csv` result values `found`, `partial`, `not-found`, `blocked`, `skipped`.
- `search_ids`, `artifact_ids`: link to `search-log.csv` and `artifact-register.csv`.

## 3. Use it

1. Start with persons on the relationship edges the question must test.
2. Add events that the period suggests checking. For example, a Soviet adult man in 1941 suggests checking military and labour-army records; a Russian German in the Warthegau in 1944 suggests checking EWZ files. Not every such person was mobilized or naturalized; absence remains bounded by coverage.
3. Rank `not-searched` cells by value for the open question, access and cost. Move the top cells into the working plan.
4. Records about relatives often name the person, for example parents in a child's birth record or siblings in a naturalization file. Add them as routes.
5. Repeat a search only on new grounds (Essential rule 11), such as a new year, patronymic or place.

The map plans searches. It does not set evidence status. Assess every record found under `evidence-protocol.md`.
