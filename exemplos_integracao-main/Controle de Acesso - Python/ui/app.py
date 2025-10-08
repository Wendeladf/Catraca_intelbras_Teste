from flask import Flask, render_template, request, jsonify
import sys, os

# ensure parent folder is on sys.path so we can import IntelbrasControleAcesso
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from IntelbrasControleAcesso import IntelbrasAccessControlAPI

app = Flask(__name__)

# serve saved files (snapshots, enrolled faces, vouchers) under /files/<path>
from flask import send_from_directory
SAVED_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 's_files'))

@app.route('/files/<path:filename>')
def serve_files(filename):
    return send_from_directory(SAVED_DIR, filename)

@app.route('/')
def index():
    return render_template('index.html')

def _make_api_from_form(form):
    ip = form.get('ip')
    user = form.get('username')
    passwd = form.get('password')
    module_path = form.get('module_path')
    if module_path:
        # allow loading a Python file dynamically; useful to point to another control module
        from importlib.machinery import SourceFileLoader
        import importlib.util
        loader = SourceFileLoader('custom_module', module_path)
        spec = importlib.util.spec_from_loader(loader.name, loader)
        custom = importlib.util.module_from_spec(spec)
        try:
            loader.exec_module(custom)
        except FileNotFoundError:
            raise Exception(f"Módulo não encontrado: {module_path}")
        if not hasattr(custom, 'IntelbrasAccessControlAPI'):
            raise Exception('Classe IntelbrasAccessControlAPI não encontrada no módulo especificado')
        return getattr(custom, 'IntelbrasAccessControlAPI')(ip, user, passwd)
    return IntelbrasAccessControlAPI(ip, user, passwd)

@app.route('/action', methods=['POST'])
def action():
    data = request.form
    cmd = data.get('cmd')
    try:
        api = _make_api_from_form(data)
        if cmd == 'open':
            res = api.open_door(int(data.get('door', 1)))
        elif cmd == 'close':
            res = api.close_door(int(data.get('door', 1)))
        elif cmd == 'state':
            res = api.get_door_state(int(data.get('door', 1)))
        elif cmd == 'time':
            res = str(api.get_current_time())
        else:
            return jsonify({'ok': False, 'msg': 'unknown command'})
        return jsonify({'ok': True, 'result': res})
    except Exception as e:
        return jsonify({'ok': False, 'msg': str(e)})


@app.route('/voucher/create', methods=['POST'])
def voucher_create():
    try:
        form = request.form
        api = _make_api_from_form(form)
        code = form.get('code')
        valid_from = form.get('valid_from')
        valid_to = form.get('valid_to')
        doors = [int(x) for x in form.get('doors','1').split(',') if x]
        single = form.get('single','true').lower() == 'true'
        res = api.create_voucher(code, valid_from, valid_to, doors=doors, single_use=single)
        return jsonify({'ok': True, 'result': res})
    except Exception as e:
        return jsonify({'ok': False, 'msg': str(e)})


@app.route('/voucher/list', methods=['GET'])
def voucher_list():
    try:
        form = request.args
        api = _make_api_from_form(form)
        res = api.list_vouchers()
        return jsonify({'ok': True, 'result': res})
    except Exception as e:
        return jsonify({'ok': False, 'msg': str(e)})


@app.route('/voucher/redeem', methods=['POST'])
def voucher_redeem():
    try:
        form = request.form
        api = _make_api_from_form(form)
        code = form.get('code')
        door = int(form.get('door', 1))
        dry = form.get('dry','true').lower() == 'true'
        res = api.redeem_voucher(code, door=door, dry_run=dry)
        return jsonify({'ok': True, 'result': res})
    except Exception as e:
        return jsonify({'ok': False, 'msg': str(e)})


@app.route('/snapshot', methods=['POST'])
def snapshot():
    try:
        form = request.form
        api = _make_api_from_form(form)
        path = api.capture_snapshot()
        # return path relative to saved dir
        rel = os.path.relpath(path, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
        return jsonify({'ok': True, 'path': rel})
    except Exception as e:
        return jsonify({'ok': False, 'msg': str(e)})


@app.route('/faces/upload', methods=['POST'])
def faces_upload():
    try:
        form = request.form
        api = _make_api_from_form(form)
        user_id = form.get('user_id')
        f = request.files.get('file')
        if not f or not user_id:
            return jsonify({'ok': False, 'msg': 'missing file or user_id'})
        tmp = os.path.join(SAVED_DIR, 'upload_%s' % f.filename)
        os.makedirs(SAVED_DIR, exist_ok=True)
        f.save(tmp)
        res = api.enroll_face_from_file(user_id, tmp)
        return jsonify({'ok': True, 'result': res})
    except Exception as e:
        return jsonify({'ok': False, 'msg': str(e)})


@app.route('/faces/recognize', methods=['POST'])
def faces_recognize():
    try:
        form = request.form
        api = _make_api_from_form(form)
        f = request.files.get('file')
        if not f:
            return jsonify({'ok': False, 'msg': 'missing file'})
        tmp = os.path.join(SAVED_DIR, 'recognize_%s' % f.filename)
        os.makedirs(SAVED_DIR, exist_ok=True)
        f.save(tmp)
        res = api.recognize_face_from_file(tmp)
        return jsonify({'ok': True, 'result': res})
    except Exception as e:
        return jsonify({'ok': False, 'msg': str(e)})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
