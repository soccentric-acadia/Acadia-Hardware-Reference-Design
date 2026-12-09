# Acadia rev-A — YAML change request (EE side)

| Item | Current YAML | Requested | Reason |
|---|---|---|---|
| M.2 M-key socket body | `socket_center_y: 17.0` | `socket_center_y: 30.0` (standoffs unchanged) | socket body would overlap J_ANA |
| M.2 B-key socket body | `socket_center_y: 42.0` | `socket_center_y: 55.0` (standoffs unchanged) | socket body would overlap U_ZB |
| Relay footprint | G6D 2×2 in 97.6–132 / 87–110 | 1×4 8×10 mm at y=93 | 2×2 bodies cannot fit with J_RLY |
| SW_PWR/SW_SVC | 6 mm PTS645 at 5 mm pitch | 4×3 mm `SW_Pinhole` land | 6 mm buttons overlap |
| J_SIM | `card_travel: 2.5` | confirm holder stroke | ⚠ holder drawing |

The ME model was built from the current YAML; these changes are logged so both
sides can be re-run together before rev-A release.
