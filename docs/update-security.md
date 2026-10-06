# Update security

Production order is HTTPS fetch → strict Ed25519 signature verification → schema
validation → full package download → signed SHA-256 verification → bounded extraction
→ complete inventory validation → recoverable pointer activation.
Every failure leaves the current application available unless it was already damaged.

SHA-256 alone is insufficient: an attacker controlling an unsigned manifest can change
both the package and its hash. Embedded public keys authenticate the exact manifest
bytes, prefixed by `Riff Racers update manifest v1` and a zero byte. Ed25519-dalek's
strict verifier rejects invalid signatures. Key IDs select only embedded trusted keys;
the manifest cannot add a new trusted key. Private signing keys live outside this repo,
with mode 0600, and never enter build configuration, packages or logs.

Rustls checks certificates normally; there is no invalid-certificate fallback.
Redirects are limited to three and each target must retain the configured HTTPS policy.
URL userinfo and fragments are rejected. Local-test builds allow only HTTP numeric
loopback and are rejected by portable release packaging. Connection/DNS requests are
bounded by a worker timeout; underlying OS DNS work may finish later without blocking
Play. Requests have deadlines, downloads a 30-second read-stall timeout and a 30-minute
total limit. Metadata is limited to 256 KiB, sidecars 16 KiB, packages 2 GiB, expanded
data 8 GiB and entries 20,000. There is no background update-server polling.

Reject duplicate JSON keys, unsupported schemas, product/channel/distribution mismatch,
malformed versions, missing signed extraction limits, invalid inventory hashes,
absolute/traversal/drive/UNC/ADS/backslash paths, reserved Windows names, trailing
spaces/dots, duplicate case-insensitive paths, links and special archive entries.
Fresh extraction directories plus create-new files prevent overwriting existing files.
Both Linux executable permissions and fixed platform entry points are validated.

Per-channel authenticated version watermarks resist replay after a newer version has
been observed. They are local state, not an elaborate trusted clock/PKI. First installation
still requires a trusted launcher/ZIP download from the release website. A compromised
player account or administrator able to replace the launcher/public keys is outside this
updater's trust boundary. A compromised signing key needs the rotation/revocation procedure.

Portable installations live in user-owned directories. No registry persistence,
PowerShell, system directory writes, process injection or telemetry is introduced.
Windows release signing and reputation testing remain separate public release gates.
Early unsigned demo binaries can trigger SmartScreen or antivirus reputation warnings;
do not fake signatures or purchase certificates as part of this task.
