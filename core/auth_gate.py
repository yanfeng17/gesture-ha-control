import streamlit as st

from core.auth_manager import load_auth, save_auth, verify_credentials

SESSION_AUTH_OK = "auth_ok"
SESSION_AUTH_USER = "auth_user"


def _render_setup():
    st.title("🔐 首次使用设置")
    st.caption("请设置账号密码后进入系统。")

    with st.form("auth_setup_form"):
        username = st.text_input("用户名", value="admin").strip()
        password = st.text_input("密码", type="password")
        confirm = st.text_input("确认密码", type="password")
        submitted = st.form_submit_button("完成设置")

    if submitted:
        if not username:
            st.error("用户名不能为空")
        elif not password:
            st.error("密码不能为空")
        elif password != confirm:
            st.error("两次输入的密码不一致")
        else:
            save_auth(username, password)
            st.session_state[SESSION_AUTH_OK] = True
            st.session_state[SESSION_AUTH_USER] = username
            st.success("设置完成，正在进入系统...")
            st.rerun()

    return False


def _render_login(auth_data):
    st.title("🔐 登录")
    st.caption("请输入账号密码以进入主界面。")

    default_user = auth_data.get("username", "admin")
    with st.form("auth_login_form"):
        username = st.text_input("用户名", value=default_user).strip()
        password = st.text_input("密码", type="password")
        submitted = st.form_submit_button("登录")

    if submitted:
        if verify_credentials(auth_data, username, password):
            st.session_state[SESSION_AUTH_OK] = True
            st.session_state[SESSION_AUTH_USER] = username
            st.success("登录成功，正在进入系统...")
            st.rerun()
        else:
            st.error("账号或密码错误")

    return False


def require_auth():
    if st.session_state.get(SESSION_AUTH_OK):
        return True
    auth_data = load_auth()
    if not auth_data:
        return _render_setup()
    return _render_login(auth_data)
