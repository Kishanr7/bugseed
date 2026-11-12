# Owner trial answer key

Open this only after reviewing the three exports.

## Trial 1

- Expected source rows: five invoices and six account-region rows.
- Expected reduced rows: one posted invoice and two active region rows.
- Both region rows must retain the same account relationship as the invoice.
- The declared account replacement should be accepted, so the retained
  account identifier should be a matching `bugseed_account_*` token in both
  files.
- Removing either region row or the invoice must lose the selected fanout.

## Trial 2

- Expected source rows: four JSONL events.
- Expected reduced rows: one event.
- Expected necessary leaf paths are `event_type`, `metadata.route`, and
  `payload.schema_version`.
- `record_id`, timestamps, source, retry count, notes, and unrelated nested
  fields should disappear if the check budget is not exhausted.
- Removing any one of the three necessary leaves must lose the selected
  routing failure.

## Trial 3

- Expected source rows: four payments and four refunds.
- Expected reduced rows: one captured payment and one pending refund.
- Their payment identifiers must still match after replacement.
- The payment and refund identifiers should use declared `bugseed_*` tokens.
- Removing either row or changing the selected state relationship must lose
  the selected failure.

For every case, `bugseed-check` should say `READY`, reduction should finish
with a confirmed fresh final check, and standalone replay should pass. The
review inventory is correct only as a navigation aid; it is not expected to
explain the business rule or certify the export safe to share.
