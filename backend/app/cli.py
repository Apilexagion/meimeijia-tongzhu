import argparse, getpass
from sqlalchemy import select
from app.main import app, User, hash_password

def main():
    p=argparse.ArgumentParser(); p.add_argument('command', choices=['create-admin']); p.add_argument('username'); a=p.parse_args()
    with app.state.session_factory() as db:
        if db.scalar(select(User).where(User.username==a.username)): raise SystemExit('该用户名已存在')
        pw=getpass.getpass('设置管理员密码（至少 12 位）：')
        if len(pw)<12: raise SystemExit('密码至少需要 12 位')
        if pw!=getpass.getpass('再次输入管理员密码：'): raise SystemExit('两次密码不一致')
        db.add(User(username=a.username,password_hash=hash_password(pw),role='admin')); db.commit()
    print('管理员账号已创建。')
if __name__=='__main__': main()
