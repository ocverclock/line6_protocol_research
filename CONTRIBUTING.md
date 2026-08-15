# Contributing protocol information

Please do not add a protocol fact without provenance.

For every new fact, record:

- device model
- device revision if known
- direction (`host -> pedal` or `pedal -> host`)
- raw frame
- interpreted function
- evidence type (`SC`, `XR`, `LAB`, `CONFLICT`, `TODO`)
- source or capture filename

Preferred lab entry example:

```text
Device: FBV Shortboard MkII
Host: <model>
Date:
Transport:
Baud:
Direction:
Raw:
Action performed:
Observed result:
Repeated tests:
Notes:
```

If a public source conflicts with a measurement, keep both records and mark the item `CONFLICT` until resolved.
