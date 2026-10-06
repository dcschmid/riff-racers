# Signing key rotation

Launcher configuration embeds a map of trusted public key IDs, not one permanent key.
Store private Ed25519 keys outside the repo and use external permission-protected paths.
Generate a key on the release workstation, never in a committed fixture:

```sh
umask 077
openssl genpkey -algorithm ED25519 -out "$RR_SIGNING_KEY_FILE"
openssl pkey -in "$RR_SIGNING_KEY_FILE" -pubout -out "$RR_SIGNING_PUBLIC_KEY_FILE"
```

Convert the public key to its raw 32-byte hex form using Python cryptography when
preparing the external launcher build configuration. Do not copy the private PEM
into project files, build environment values, CI output or packages.

Rotation: distribute a manually updated launcher trusting both old and new key IDs;
publish sidecars carrying signatures from both keys over the identical manifest bytes;
verify old and new launchers against the same fixture; after adoption remove the old
key from a later launcher release and stop signing with it. Key IDs are stable labels,
not authority granted by the remote manifest. Game packages do not update launcher trust.

The current signing helper emits one signature; for dual signing run candidate
preparation for each external key and combine the two signature entries in the
sidecar without changing the signed body bytes. Validate each candidate with both
launcher key configurations before publication. No elaborate PKI is introduced.

An already compromised trusted key cannot safely authorize its own revocation.
Revocation requires a trusted manually distributed launcher and an explicit release
incident procedure. Offline/manual launcher self-update is the current trust path.
