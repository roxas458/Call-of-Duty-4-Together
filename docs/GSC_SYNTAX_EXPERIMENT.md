# Neutral GSC syntax experiment

This isolated branch adds an optional independent lexer/parser check for the unchanged neutral developer-map display source. It uses gscp pinned to commit 6bbc2cc9cf842c23c1b9409228574e2552c314f4. The pinned implementation's command-line interface takes a single input filename (different from some README examples). The parser is not an IW3 compiler; its dialect coverage can differ. The report must not be interpreted as runtime support. No game installation, assets, SDK, gameplay changes, or personal diagnostic information are included.

The workflow builds the parser in an isolated CI runner with read-only repository permissions and uploads its JSON output. Nonempty diagnostics are flagged for review, not assumed to be engine errors. Even a clean parse does not validate engine builtins, native integration, or campaign compatibility. Main remains at the previously validated release until the experiment is reviewed.
