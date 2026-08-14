# Jupyter Notebook 配置文件
# 禁用 SSL 证书验证以解决 Windows 系统证书加载问题

# 禁用 SSL 证书文件
c.NotebookApp.certfile = ''
c.NotebookApp.keyfile = ''

# 禁用自动加载系统证书
import ssl
import os

# 设置环境变量禁用证书验证
os.environ['REQUESTS_CA_BUNDLE'] = ''
os.environ['SSL_CERT_FILE'] = ''

# 配置 SSL 上下文，不加载系统证书
def _create_ssl_context():
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    return context

# 禁用任何 SSL 相关的证书加载
c.NotebookApp.ssl_context = None
c.NotebookApp.tornado_settings = {
    'ssl_options': {
        'ca_certs': None,
        'cert_reqs': ssl.CERT_NONE
    }
}

# 设置允许的 IP 地址
c.NotebookApp.ip = 'localhost'
c.NotebookApp.port = 8888
c.NotebookApp.open_browser = True