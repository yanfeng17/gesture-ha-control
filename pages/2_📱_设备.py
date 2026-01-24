
import streamlit as st
import sys
import os

# Add root to path
current_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.join(current_dir, '..')
sys.path.append(root_dir)

from core.config_manager import config_manager
from core.ha_client import HomeAssistantClient
from core.gesture_names import get_cn_name
from core.service_translations import translate_service_desc
from core.auth_gate import require_auth

st.set_page_config(page_title="Devices", page_icon="📱")
if not require_auth():
    st.stop()
st.title("📱 设备浏览器")

# Auto-initialize client from config if not in session
if 'ha_client' not in st.session_state:
    url = config_manager.get('ha.url')
    token = config_manager.get('ha.token')
    verify_ssl = config_manager.get('ha.verify_ssl', True)
    
    if url and token:
        st.session_state.ha_client = HomeAssistantClient(url, token, verify_ssl)

# Check connection
if 'ha_client' not in st.session_state:
    st.warning("请先在设置页面配置 Home Assistant 连接")
    st.stop()

client = st.session_state.ha_client

# Tabs for organization
tab1, tab2 = st.tabs(["🏠 实体浏览", "⚡ 动作测试"])

with tab1:
    st.subheader("实体列表")
    
    # Fetch entities
    states = client.get_states()
    if not states:
        st.error("无法获取实体列表")
    else:
        # Domain filter
        all_domains = sorted(set([s['entity_id'].split('.')[0] for s in states]))
        selected_domains = st.multiselect(
            "筛选域 (Domain)", 
            all_domains, 
            default=[]
        )
        
        # Filter states
        if selected_domains:
            filtered_states = [s for s in states if s['entity_id'].split('.')[0] in selected_domains]
        else:
            filtered_states = states
        
        # Display count
        st.caption(f"共 {len(filtered_states)} 个实体")
        
        # Display as expandable items
        for state in filtered_states[:50]:  # Limit to 50 for performance
            entity_id = state.get('entity_id')
            friendly_name = state.get('attributes', {}).get('friendly_name', entity_id)
            current_state = state.get('state', 'unknown')
            
            with st.expander(f"{friendly_name} ({entity_id})"):
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("当前状态", current_state)
                with col2:
                    domain = entity_id.split('.')[0]
                    st.metric("域", domain)
                
                # Show attributes
                attrs = state.get('attributes', {})
                if attrs:
                    st.json(attrs)

with tab2:
    st.subheader("⚡ 动作测试工具")
    st.info("🔧 执行开发者工具以可运行 Home Assistant 中任何动作。")
    
    # Fetch all services/actions
    services_data = client.get_services()
    
    if not services_data:
        st.error("无法获取动作列表")
    else:
        # Build action list
        actions_list = []
        for domain_data in services_data:
            domain = domain_data.get('domain')
            services = domain_data.get('services', {})
            for service_name, service_info in services.items():
                desc = service_info.get('description', '')
                actions_list.append({
                    'label': f"{domain}.{service_name}",
                    'domain': domain,
                    'service': service_name,
                    'description': desc,
                    'info': service_info
                })
        
        # Sort actions
        actions_list.sort(key=lambda x: x['label'])
        action_labels = [a['label'] for a in actions_list]
        
        # Action Selection
        st.markdown("### 动作")
        selected_action_label = st.selectbox(
            "输入关键字以搜索动作",
            action_labels,
            label_visibility="collapsed"
        )
        
        selected_action = next((a for a in actions_list if a['label'] == selected_action_label), None)
        
        if selected_action:
            desc = selected_action['description']
            cn_desc = translate_service_desc(desc)
            st.caption(f"ℹ️ {cn_desc}")
            
            st.markdown("---")
            
            # Target Selection
            st.markdown("### 目标")
            st.caption("选择此动作将作用于哪些实体、设备、区域或标签。可选择多个目标。")
            
            # Get entities for this domain
            domain = selected_action['domain']
            states = client.get_states()
            domain_entities = [s for s in states if s['entity_id'].split('.')[0] == domain]
            
            entity_options = []
            for e in domain_entities:
                eid = e['entity_id']
                fname = e.get('attributes', {}).get('friendly_name', eid)
                entity_options.append({
                    'id': eid,
                    'label': f"{fname} ({eid})"
                })
            
            if entity_options:
                selected_entities = st.multiselect(
                    "选择实体",
                    options=[e['id'] for e in entity_options],
                    format_func=lambda x: next((e['label'] for e in entity_options if e['id'] == x), x)
                )
            else:
                selected_entities = []
                st.info(f"此域 ({domain}) 下暂无可用实体")
            
            st.markdown("---")
            
            # Execute Button
            if st.button("🚀 执行动作", type="primary"):
                if not selected_entities:
                    st.warning("请至少选择一个目标实体")
                else:
                    success_count = 0
                    for entity_id in selected_entities:
                        result = client.call_service(
                            selected_action['domain'],
                            selected_action['service'],
                            {"entity_id": entity_id}
                        )
                        if result:
                            success_count += 1
                    
                    if success_count == len(selected_entities):
                        st.success(f"✅ 已成功执行 {selected_action['label']} 于 {success_count} 个实体")
                    else:
                        st.warning(f"⚠️ 执行完成：成功 {success_count}/{len(selected_entities)}")
