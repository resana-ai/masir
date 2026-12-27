# Image references for Masir

The default chart uses the configured tag or the chart application version.
To pin a build, set each entry under `image.digests` to the complete published
`sha256` digest of the corresponding image. Use the final part of its repository
name as the key. With default components this includes `api` and `web`.
A pinned image takes precedence over its tag.

The migration job and every service using the API image share the `api` digest.
Set `image.requireDigests` to `true` in release values to reject missing pins for any
rendered image, including the smoke test. Supply pins for additional components
when enabling them.

Render the release values first and inspect the resulting image references.
Validate image availability separately. Store the verified values with the
release so rollback uses the original artifacts.
