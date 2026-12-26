# สำหรับคนเขียนโค้ด

ต้องมี Python 3.12 ขึ้นไป รันคำสั่งในโฟลเดอร์ `developer`

- **เปิดจากโค้ด**: `pip install -r src/requirements.txt` แล้ว `python src/app.py`
- **ออกรุ่นใหม่**: `python tools/release.py "- มีอะไรใหม่ | What is new"` สร้าง `src/version.json` ใหม่ แล้ว push ขึ้น `main` โปรแกรมของทุกคนจะเห็นรุ่นใหม่เอง
- **ข้อความ 2 ภาษา**: เขียนโค้ดเป็นไทย คำอังกฤษอยู่ใน `src/en.json` รัน `python tools/texts.py` เพื่อดูข้อความที่ยังไม่แปล
- **ตัวเปิด**: `PriceOverlay.exe` สร้างจาก `tools/launcher.c` ครั้งแรกเรียก `tools/setup.bat` ให้เตรียม Python ใน `developer/python`
- **ข้อมูลหลังแพตช์เกม**: `tools/craft.py`, `tools/maps.py`, `tools/stash.py`, `tools/expedition.py`
- เทสต์ของต้นฉบับพร้อมภาพตัวอย่างอยู่ที่ [drydream/priceoverlay](https://github.com/drydream/priceoverlay)
