# -*- coding: utf-8 -*-
from flask import Flask, request, jsonify

app = Flask(__name__)

@app.route('/tt', methods=['POST'])
def tt():
    # 获取POST请求中的p1参数
    p1 = request.json.get('p1')
    
    # 验证p1是否为整数类型
    if not isinstance(p1, int):
        return jsonify({'error': 'p1必须是整数类型'}), 400
    
    # 构造包含p1的响应字符串
    r1 = "收到的p1参数值是: {}".format(p1)
    
    # 返回响应
    return jsonify({'r1': r1})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=8000)