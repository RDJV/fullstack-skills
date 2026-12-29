# Checklist for a skill description

Beforehand, Claude sees only the name, `description` and `when_to_use` of a skill. That text has to do two things: make the skill load when it should, and keep it away when it shouldn't.

## `description`

- [ ] **The main task is in the first sentence.** If there is too much text the end is dropped, so nothing you can't do without may be there.
- [ ] **It says what the skill does and when it is needed.** A topic alone ("Information about migrations") doesn't tell Claude when to load it.
- [ ] **The words are the user's.** Claude compares with the request, so "add an endpoint" works better than "extension of the API layer".
- [ ] **The boundary is clear if there is a related task or skill.** For example: "Not for rolling back a migration." Otherwise the skill loads there too.
- [ ] **The steps are not in it.** With a summary, Claude can start working without loading the skill.

## `when_to_use`

- [ ] **Three to six phrases that someone really types**, including short and informal ones: "new route", "npm audit is complaining".
- [ ] **The phrases really differ from each other.** Variants with almost the same words cost characters and add nothing.
- [ ] **Both languages, if the team works in two languages.** Technical terms stay the way the team uses them.
- [ ] **No repetition of `description`.** The two fields are placed one after the other.

## Length and form

- [ ] **Together at most 600 characters; the hard limit is 1,536.** Above that limit the text is cut off. Shorter is better: all descriptions share one budget, and when it is full the least used skills lose their description.
- [ ] **Valid YAML.** Put a text with a colon followed by a space in quotes. With invalid YAML the skill loads without a description.
- [ ] **No angle brackets.** They appear in the list as `&lt;` and `&gt;`.

## Check

- [ ] **The three requests that should activate it fit the text without knowledge of the procedure.** Read only the description, because Claude sees no more than that either.
- [ ] **The two related requests don't fit it.** If they do, sharpen the boundary instead of adding more phrases.
- [ ] **No existing skill fits those requests equally well.** Two skills with the same words make the choice random.

## Example

Weak, because it names no task and no moment:

```yaml
description: Guidelines and best practices for the database.
```

Good:

```yaml
description: Creates a database migration and checks it, from schema change to test on an empty database. Use for every change to a table, column or index. Not for rolling back a migration in production.
when_to_use: 'For example: "add a column", "new table for invoices", "create a migration", "this query needs an index".'
```

With `disable-model-invocation: true` only the user sees the description, in the `/` menu. Put the consequence first then ("Publishes a new version to npm") and keep `when_to_use` short. It doesn't activate Claude; the pointer in CLAUDE.md does that work.
