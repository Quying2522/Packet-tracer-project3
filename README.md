# Packet-tracer-project3

## Sinh lại Lab.pkt bằng code

`build_lab.py` dùng module `pkt_core` (adapter trong `pkt_core.py`, bọc thư viện
`packet-tracer-pkt-format` — xem `requirements.txt`) để tạo `Config/Lab.pkt`
và xuất lại `Config/R1.txt`–`R3.txt`:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python build_lab.py
```

Kiểm tra file đã sinh (mở được bằng `pkt audit` và Cisco Packet Tracer 9.0.1):

```bash
.venv/bin/pkt audit Config/Lab.pkt
```