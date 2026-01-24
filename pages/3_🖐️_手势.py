
import streamlit as st
import sys
import os
import json
import requests
import pandas as pd

# Add root to path
current_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.join(current_dir, '..')
sys.path.append(root_dir)

from core.config_manager import config_manager
from core.ha_client import HomeAssistantClient
from core.service_translations import translate_service_desc
from core.gesture_names import get_cn_name, GESTURE_NAMES_CN
from core.auth_gate import require_auth

# Initialize a temporary ActionDispatcher just to read/write files
class ConfigEditor:
    def __init__(self):
        # Fix path handling - use absolute paths
        self.mappings_path = os.path.abspath(os.path.join(root_dir, 'data', 'gesture_mappings.json'))
        # Ensure directory exists
        os.makedirs(os.path.dirname(self.mappings_path), exist_ok=True)
        
        self.mappings = []
        self.load_mappings()

    def load_mappings(self):
        if not os.path.exists(self.mappings_path):
            self.mappings = []
            return
        try:
            with open(self.mappings_path, 'r', encoding='utf-8') as f:
                self.mappings = json.load(f)
        except Exception as e:
            # st.error(f"Load error: {e}") # Cannot use st.* in init easily if not in main thread
            print(f"Error loading mappings: {e}")
            self.mappings = []

    def save_mappings(self):
        try:
            # Check directory permissions/existence again
            base_dir = os.path.dirname(self.mappings_path)
            if not os.path.exists(base_dir):
                os.makedirs(base_dir, exist_ok=True)
                
            with open(self.mappings_path, 'w', encoding='utf-8') as f:
                json.dump(self.mappings, f, indent=2, ensure_ascii=False)
            
            # Notify server to reload
            try:
                # Use localhost:5000 as they are likely in same net namespace or local
                requests.get("http://localhost:5000/reload_config", timeout=1)
            except:
                st.warning("配置已保存，但未能通知后台服务热重载 (服务可能未运行)")
                
        except Exception as e:
            # Re-raise to be caught by UI
            raise e

# Helper functions to fetch HA data
@st.cache_data(ttl=60)
def fetch_ha_data():
    client = HomeAssistantClient(
        base_url=config_manager.get('ha.url', 'http://homeassistant.local:8123'),
        token=config_manager.get('ha.token', '')
    )
    
    if not client.check_connection():
        return [], [], {}

    states = client.get_states()
    services = client.get_services()
    
    # Process Entities
    entities = []
    for s in states:
        eid = s.get('entity_id')
        fname = s.get('attributes', {}).get('friendly_name', eid)
        domain = eid.split('.')[0]
        entities.append({
            "id": eid,
            "name": f"{fname} ({eid})",
            "domain": domain
        })
    
    # Process Services (Flattened)
    # actions_list = [{"label": "light.turn_on", "domain": "light", "service": "turn_on", "desc": "..."}]
    actions_list = []
    
    for d in services:
        domain = d.get('domain')
        srvs = d.get('services', {})
        for srv_name, srv_data in srvs.items():
            desc = srv_data.get('description', '')
            name = srv_data.get('name', '') # Newer HA versions might have name
            
            label = f"{domain}.{srv_name}"
            # Add description to label if short
            # But standardized HA Dev Tools style is usually searching by ID
            
            actions_list.append({
                "label": label,
                "domain": domain,
                "service": srv_name,
                "description": desc,
                "full_label": f"{label} - {desc}" if desc else label
            })
            
    # Sort actions
    actions_list.sort(key=lambda x: x['label'])
        
    return entities, actions_list, {}

st.set_page_config(page_title="Gestures", page_icon="🖐️")
if not require_auth():
    st.stop()
st.title("🖐️ 手势动作映射")

st.info("参考 Home Assistant 开发者工具设计的配置界面。选择动作，然后选择目标实体。")

# Use local editor instead of session state dispatcher
editor = ConfigEditor()
mappings = editor.mappings

# Fetch HA Data
with st.spinner("正在从 Home Assistant 获取元数据..."):
    ha_entities, ha_actions, _ = fetch_ha_data() # We changed return signature

if not ha_entities:
    st.warning("无法连接到 Home Assistant，将使用手动输入模式。")
    HA_AVAILABLE = False
else:
    HA_AVAILABLE = True

# List of available gestures
AVAILABLE_GESTURES = [
    "CLOSED_FIST", "OPEN_PALM", "POINTING_UP", 
    "THUMBS_DOWN", "THUMBS_UP", "PEACE", 
    "I_LOVE_YOU", "OK_SIGN"
]

# Helper to find index
def get_index(options, value, default=0):
    try:
        return options.index(value)
    except ValueError:
        return default

# Display Mappings
st.subheader("现有映射")

for i, mapping in enumerate(mappings):
    gesture_name = mapping.get('gesture')
    entity_id = mapping.get('action', {}).get('entity_id')
    desc = mapping.get('description', '')
    
    # Find friendly name for header
    friendly_header = entity_id
    if HA_AVAILABLE:
        for e in ha_entities:
            if e['id'] == entity_id:
                friendly_header = e['name']
                break
    
    expand_label = f"{gesture_name} ➔ {friendly_header}"
    if desc:
        expand_label += f" | {desc}"
        
    with st.expander(expand_label):
        
        # 1. Gesture Selection
        new_gesture = st.selectbox(
            "触发手势", 
            AVAILABLE_GESTURES, 
            index=get_index(AVAILABLE_GESTURES, gesture_name),
            format_func=lambda x: get_cn_name(x),
            key=f"gest_{i}"
        )
        
        # Action Data
        action = mapping.get('action', {})
        current_domain = action.get('domain', 'light')
        current_service = action.get('service', 'turn_on')
        current_entity = action.get('entity_id', '')
        
        current_action_str = f"{current_domain}.{current_service}"
        
        if HA_AVAILABLE:
            # 2. Unified Action Selection
            action_options = [a['label'] for a in ha_actions]
            # Try to match current action
            if current_action_str not in action_options:
                action_options.insert(0, current_action_str)
            
            selected_action_str = st.selectbox(
                "动作 (Action)",
                options=action_options,
                index=get_index(action_options, current_action_str),
                help="搜索并选择要执行的服务，例如 light.turn_on",
                key=f"act_{i}"
            )
            
            # Find metadata for selected action
            selected_action_meta = next((a for a in ha_actions if a['label'] == selected_action_str), None)
            
            if selected_action_meta:
                new_domain = selected_action_meta['domain']
                new_service = selected_action_meta['service']
                action_desc = selected_action_meta['description']
                # 翻译服务描述
                cn_desc = translate_service_desc(action_desc)
                st.caption(f"ℹ️ {cn_desc}")
            else:
                # Fallback
                new_domain = selected_action_str.split('.')[0] if '.' in selected_action_str else 'light'
                new_service = selected_action_str.split('.')[1] if '.' in selected_action_str else 'turn_on'
            
            # 3. Targeted Entity Selection
            # Filter entities by domain
            valid_entities = [e for e in ha_entities if e['domain'] == new_domain]
            entity_ids = [e['id'] for e in valid_entities]
            entity_names = [e['name'] for e in valid_entities]
            
            # Handle current entity
            if current_entity and current_entity not in entity_ids:
                 # If old entity doesn't match new domain, maybe we should clear it?
                 # Or keep it if it looks like a manual entry
                 entity_ids.insert(0, current_entity)
                 entity_names.insert(0, f"{current_entity} (未知)")
            
            new_entity = st.selectbox(
                "目标实体 (Targets)",
                options=entity_ids,
                format_func=lambda x: entity_names[entity_ids.index(x)] if x in entity_ids else x,
                index=get_index(entity_ids, current_entity),
                key=f"ent_{i}"
            )
            
        else:
            # Manual Mode
            col1, col2 = st.columns(2)
            current_action_combo = f"{current_domain}.{current_service}"
            new_action_combo = col1.text_input("动作 (Domain.Service)", value=current_action_combo, key=f"act_{i}")
            if '.' in new_action_combo:
                new_domain, new_service = new_action_combo.split('.', 1)
            else:
                new_domain, new_service = 'light', 'turn_on'
                
            new_entity = col2.text_input("实体 ID", value=current_entity, key=f"ent_{i}")
        
        new_desc = st.text_input("描述 / 备注", value=desc, placeholder="例如：打开客厅主灯", key=f"desc_{i}")
        
        # Control Buttons
        col_btn1, col_btn2 = st.columns([1, 5])
        with col_btn1:
            if st.button("保存", key=f"save_{i}", type="primary"):
                mappings[i] = {
                    "gesture": new_gesture,
                    "action": {
                        "domain": new_domain,
                        "service": new_service,
                        "entity_id": new_entity
                    },
                    "description": new_desc
                }
                editor.mappings = mappings
                editor.save_mappings()
                st.success("已保存")
                st.rerun()
        with col_btn2:
             if st.button("删除", key=f"del_{i}"):
                mappings.pop(i)
                editor.mappings = mappings
                editor.save_mappings()
                st.rerun()

st.markdown("---")
st.subheader("添加新动作")

# New Mapping UI mimicking the above
n_gesture = st.selectbox(
    "触发手势", 
    AVAILABLE_GESTURES,
    format_func=lambda x: get_cn_name(x),
    key="n_gest"
)

if HA_AVAILABLE:
    n_action_options = [a['label'] for a in ha_actions]
    # Default to light.toggle
    def_act = "light.toggle"
    if def_act not in n_action_options and n_action_options:
        def_act = n_action_options[0]
        
    n_selected_action = st.selectbox(
        "动作 (Action)", 
        options=n_action_options,
        index=get_index(n_action_options, def_act),
        key="n_act"
    )
    
    n_meta = next((a for a in ha_actions if a['label'] == n_selected_action), None)
    if n_meta:
        n_domain = n_meta['domain']
        n_service = n_meta['service']
        # 翻译服务描述
        cn_desc = translate_service_desc(n_meta['description'])
        st.caption(f"ℹ️ {cn_desc}")
    else:
        n_domain, n_service = 'light', 'toggle'
        
    # Entity Filter
    n_valid_ents = [e for e in ha_entities if e['domain'] == n_domain]
    n_ent_ids = [e['id'] for e in n_valid_ents]
    n_ent_names = [e['name'] for e in n_valid_ents]
    
    n_entity = st.selectbox(
        "目标实体 (Targets)",
        options=n_ent_ids,
        format_func=lambda x: n_ent_names[n_ent_ids.index(x)] if x in n_ent_ids else x,
        key="n_ent"
    )
else:
    c1, c2 = st.columns(2)
    n_act_in = c1.text_input("动作", value="light.toggle", key="n_act")
    if '.' in n_act_in:
        n_domain, n_service = n_act_in.split('.', 1)
    else:
        n_domain, n_service = 'light', 'toggle'
    n_entity = c2.text_input("实体 ID", key="n_ent")

n_desc = st.text_input("描述 / 备注", placeholder="可选", key="n_desc")

if st.button("添加映射", type="primary", key="n_add"):
    # 验证输入
    errors = []
    
    if not n_entity or n_entity == "":
        errors.append("请选择或输入目标实体")
    
    if not n_domain or not n_service:
        errors.append("请选择有效的动作")
    
    if errors:
        for err in errors:
            st.error(err)
    else:
        new_entry = {
            "gesture": n_gesture,
            "action": {
                "domain": n_domain,
                "service": n_service,
                "entity_id": n_entity
            },
            "description": n_desc
        }
        
        try:
            # Debug info
            st.info(f"正在保存到: {editor.mappings_path}")
            
            mappings.append(new_entry)
            editor.mappings = mappings
            editor.save_mappings()
            
            # Verify file write
            if os.path.exists(editor.mappings_path):
                size = os.path.getsize(editor.mappings_path)
                st.success(f"✅ 保存成功! 文件大小: {size} bytes")
                st.info("数据已写入磁盘。请手动刷新页面查看上方列表更新。")
            else:
                st.error(f"❌ 文件未找到: {editor.mappings_path}")
            
            # Show updated JSON immediately
            st.markdown("### JSON 配置 (新)")
            st.json(mappings)
            
            # 暂时移除rerun以诊断问题
            # st.rerun()
            
        except Exception as e:
            st.error(f"保存失败: {e}")

st.markdown("### JSON 配置")
st.json(mappings)
