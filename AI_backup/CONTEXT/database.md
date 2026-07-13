# Relational Schema Reference Manual

## 1. Relational Schema Blueprint (Text-Based)
[students] ───────── (1:N) ────────> [attendance]
│                                    │
(Primary: roll_number)               (Indexed: date_record)
│
(1:1)
v
[users] <─────────── (1:1) ───────── [teachers]