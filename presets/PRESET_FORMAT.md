# Preset pack format

A preset pack is a small JSON file. It contains **only numbers**, so loading a pack can never run code on your computer. Both the browser app and the Python tool read the same file and give the same result.

```json
{
  "format": "batchgrade-presets",
  "version": 1,
  "name": "My Pack",
  "presets": [
    { "id": "my-look", "name": "My Look", "spec": { "curve": 0.3, "saturation": 1.1 } }
  ]
}
```

- `id`: lowercase letters, numbers and `-` (used by `--preset` in Python)
- `name`: what the app shows (up to 24 characters)

## `spec` settings

Every setting is optional. A setting you leave out does nothing.

| Setting | Range | What it does |
|---|---|---|
| `bw` | `true` / `false` | Black and white |
| `curve` | 0 – 1 | Film-style S-curve strength |
| `shadows` | -60 – 60 | Lift (+) or deepen (−) dark areas |
| `highlights` | -60 – 60 | Recover (+) bright areas |
| `gain` | `[r,g,b]`, each 0.7 – 1.3 | Multiply each colour channel |
| `offset` | `[r,g,b]`, each -40 – 40 | Add to each colour channel |
| `saturation` | 0 – 2 | 1 = unchanged, 0 = grey |
| `contrast` | 0.5 – 1.6 | 1 = unchanged |
| `shadowTint` | `[r,g,b]`, each -40 – 40 | Colour added to dark areas |
| `highlightTint` | `[r,g,b]`, each -40 – 40 | Colour added to bright areas |
| `fade` | 0 – 60 | Lifts the black point (matte look) |

They are applied in that order. Values outside a range are rejected with a clear message.
