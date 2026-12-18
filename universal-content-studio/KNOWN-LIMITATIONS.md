# Known limitations

- The detected Windows machine has Intel integrated graphics. NVENC, AMF and target RTX hardware need qualification on supported systems.
- Calibration uses the opening sample. It cannot guarantee the whole export's visual quality or predict the output size of later shots. A single short sample also adds overhead.
- HyperFrames cannot complete browser startup in the tested Windows environment, even with writable cache and software mode. Motion export requires a working local browser and a successful check.
- Protected horizontal ranges need evidence from the actual shot. Very different aspect ratios may create substantial padding. Use timestamped review to choose between context, subject size and padding.
- The existing optional Telugu voice, editable timeline handoff and advanced reference tools were preserved. No new Telugu listener review, Resolve session, or held-out reference reconstruction was done.
- The local audio checks cover processing and decoding. They do not establish a new listening or blinded creative quality rating.
- No measured agent-token savings or live business outcome is claimed.
