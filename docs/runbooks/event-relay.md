# Runbook: events

Masir writes its events to `api.outbox` in the transaction of the change. The relay sends them to Kafka in order. The
consumer reads the events of Core and the other products and notes each one in `api.processed_events`. The numbers
behind the alerts are at `/metrics` of the API, which only the cluster's Prometheus reaches.

## Cohort consent withdrawals

Roll out the relay that excludes `core.withdraw_share` before the API and jobs worker start creating
these private rows. Like `core.audit`, they belong to the Core HTTP API. Never forward either topic to Kafka.
The member's individual progress disappears locally as soon as an opt-out commits. Leaving and erasing the
account also queue withdrawal. If the immediate request fails or the member changed their choice by
joining again, the jobs process retries the old grant once a minute. A later opt-in gets a new grant.

```sql
SELECT id, created_at, last_error, set_aside_at
FROM api.outbox
WHERE topic = 'core.withdraw_share' AND published_at IS NULL
ORDER BY created_at;
```

Check the jobs process, Core connectivity and the organization's installation when rows remain open.
Masir uses its own `core.grants:write` scope. A malformed grant identifier is set aside for investigation.
Repair the source before retrying. Retain outstanding withdrawals until Core confirms delivery.

## A data request is open (MasirDataRequestOpen, page)

Core asked Masir to delete or export what it holds about a person, and it is not finished. It is tried again every
minute, and each try writes a line with `ALARM` in the log. Nobody else's events wait for it.

```sql
SELECT event_id, type, last_error, processed_at FROM api.processed_events WHERE open_event IS NOT NULL;
```

`last_error` names the answer of Core. 403: the product's client lost a right, or the organisation removed the
product. 404: Core does not know the request; ask Core's team before you do anything. A `KeyError` or `ValueError`:
the request is not one that this version understands, so update the product.

Repair the cause and wait a minute. Do not delete the row: the person's data would stay without anybody knowing.

The same alert stands for the audit entry of a deletion that Core refuses. The data is gone, but the proof is missing
in Core's audit trail:

```sql
SELECT id, last_error, created_at FROM api.outbox WHERE topic = 'core.audit' AND last_error LIKE 'refused%' AND set_aside_at IS NULL;
```

Known limit: when Core takes an audit entry and its answer is lost, the entry is sent again and stands twice in Core's
trail. Both have the same `meta.entry_id`.

## Something was set aside (MasirEventRefused, ticket)

It was refused for good, so the rest went on without it. Look why:

```sql
-- going out: too large, or not readable
SELECT id, topic, last_error, created_at FROM api.outbox WHERE set_aside_at IS NOT NULL;
-- coming in: the event does not have what Masir needs
SELECT event_id, type, last_error, processed_at FROM api.processed_events WHERE last_error IS NOT NULL AND open_event IS NULL;
```

Send one that goes out again after its cause is repaired. Later events about the same record were already sent, so
check first that an old one does no harm:

```sql
UPDATE api.outbox SET set_aside_at = NULL, last_error = NULL WHERE id = '<id>';
```

For one that comes in: delete its row in `api.processed_events`, find the event by its id on the topic (the type
without its last part) and publish the same bytes again. Products that already have it skip it by its id.

```sh
rpk topic consume <topic> -o start:end -f '%v\n' | grep '<event id>' | rpk topic produce <topic> -f '%v\n'
```

When nothing needs to be done, end the alert: delete the row in `api.outbox`, or set `last_error` to NULL in
`api.processed_events`.

## Events wait (MasirOutboxWaiting, page)

The oldest event has waited more than five minutes. Is the relay running (`kubectl get deploy masir-relay`), and does
it reach Kafka? Rows with the topic `core.audit` are sent by `masir-jobs` to Core. Nothing is lost: it all goes out,
in order, once the way is free.

## Nobody reports (MasirOutboxUnknown, page)

`/metrics` gives no answer. Is the API running, does it reach PostgreSQL, and does Prometheus reach it (the network
policy lets only the namespace `monitoring` in)?
