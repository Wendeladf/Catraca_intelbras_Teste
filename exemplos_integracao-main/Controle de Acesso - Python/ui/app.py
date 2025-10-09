from flask import Flask, render_template, request, jsonify
import sys, os

# ensure parent folder is on sys.path so we can import IntelbrasControleAcesso
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from IntelbrasControleAcesso import IntelbrasAccessControlAPI

app = Flask(__name__)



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




if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
