from IntelbrasControleAcesso import IntelbrasAccessControlAPI
from datetime import datetime, timedelta
import os

IP = '10.1.35.156'
USER = 'admin'
PASS = 'acesso1234'

api = IntelbrasAccessControlAPI(IP, USER, PASS)

print('Criando voucher de teste...')
now = datetime.now()
start = (now - timedelta(minutes=5)).strftime('%Y-%m-%d %H:%M:%S')
end = (now + timedelta(hours=2)).strftime('%Y-%m-%d %H:%M:%S')
code = 'VOUCHER-TEST-001'

v = api.create_voucher(code, start, end, doors=[1], single_use=True)
print('Voucher criado:', v)

print('\nListando vouchers...')
print(api.list_vouchers())

print('\nDry-run resgate voucher:')
print(api.redeem_voucher(code, door=1, dry_run=True))

# Test capture snapshot (if device supports)
try:
    snap = api.capture_snapshot()
    print('\nSnapshot salvo em:', snap)
except Exception as e:
    print('\nSnapshot falhou (ok em alguns dispositivos):', e)

# If pillow installed, demonstrate enroll and recognition (user must provide a test image path via env TEST_FACE_PATH)
face_img = os.environ.get('TEST_FACE_PATH')
if face_img and os.path.exists(face_img):
    print('\nEnrolling face from provided image...')
    res = api.enroll_face_from_file('tourist1', face_img)
    print('Enroll result:', res)
    print('\nRecognizing from same image...')
    rec = api.recognize_face_from_file(face_img)
    print('Recognition result:', rec)
else:
    print('\nNo TEST_FACE_PATH provided or file not found; skip face recognition demo.')

print('\nFim do teste.')
