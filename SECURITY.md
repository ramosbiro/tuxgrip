# Security

- The page is served on `127.0.0.1`, on a port chosen at each start, and every request needs a random token and our own host name, so other websites cannot use it.
- Settings that belong to root go through `/usr/libexec/tuxgrip-helper`, started by polkit only for the person in the active local session. It receives a name and a value, never a path: names, paths and accepted values come from the profile of the model that the firmware reports, in files owned by root.
- The helper can also copy the input reports of that controller, read only.
- TuxGrip never uses the network.

Please report problems privately through [GitHub security advisories](https://github.com/ramosbiro/tuxgrip/security/advisories/new).
