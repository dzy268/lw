import pymysql
pymysql.version_info = (2, 2, 1, 'final', 0)  # 伪装成 2.2.1
pymysql.install_as_MySQLdb()