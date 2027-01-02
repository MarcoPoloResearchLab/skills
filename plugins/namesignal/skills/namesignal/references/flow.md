# NameSignal search flow

## Generate names

1. Get the business description from the user. Keep their wording.
2. Call `settings_get` for the available sources, the default sources, and the naming priority.
3. Call `pricing_get` for `required_names`, the base price `llm`, and the price of each source in `sources`.
4. Add the base price and the selected source prices. Show the total and get confirmation.
5. Call `searches_create` with a new UUID in `request_id`, the description in `business_description`, and the confirmed `sources` and `naming_priority`.
   Set `quoted_names` to `required_names` and `quoted_credits` to the confirmed total.
6. Read progress with `searches_get` until the search is completed. A search that starts through MCP sends no completion email.

The naming priority is `balanced`, `short`, `expressive`, or `descriptive`.
An empty `sources` list checks domain availability only.

## Check one name

1. Send the name as the user writes it in `names_check`, with at least one source.
2. Set `quoted_names` to `1`. Set `quoted_credits` to the sum of the selected source prices, without the base price.
3. Get confirmation of the price before the call.
4. Read the evidence in `name_check` with `searches_get`.

## Add names

When a completed search offers `next_batch`, show its price and get confirmation.
Then call `searches_add` with the offered batch ID and price.

## Retry safely

If a call does not confirm that NameSignal accepted a search, repeat it with the same `request_id` and the same input.
Use a new `request_id` only for a new search.
For an unconfirmed batch, repeat the same batch ID and price.
If the server rejects the sign-in, ask the user to authenticate the connection again in the MCP client.

## Report

For each name, give the returned decision, the evidence, and any source that did not complete.
Return fewer names when the evidence supports fewer names.
