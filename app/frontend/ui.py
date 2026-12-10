def render():
    """№5 зертхана: Requests арқылы сол FastAPI-мен жұмыс істейтін Streamlit панелі."""
    import os
    from datetime import date,timedelta
    import streamlit as st
    import pandas as pd
    from app.frontend.api import SalonApi
    
    st.set_page_config(page_title='SÄN · Басқару',page_icon='✳',layout='wide')
    st.markdown('''<style>
    .stApp{background:#171613;color:#eae1d4}header[data-testid="stHeader"]{background:#171613}
    [data-testid="stSidebar"]{background:#211f1a;border-right:1px solid #3a342c}
    h1,h2,h3{font-family:Georgia,serif!important;font-weight:400!important;letter-spacing:-.025em}
    h1{font-size:3.5rem!important}.stButton>button,.stFormSubmitButton>button{border:1px solid #73614e;background:#b99b77;color:#191713;border-radius:6px}
    .brand{font:48px Georgia,serif;color:#efe4d2;letter-spacing:-3px}.brand small{font:10px sans-serif;letter-spacing:3px;margin-left:18px}
    [data-testid="stMetric"]{background:#211f1a;padding:22px;border:1px solid #3a342c;border-radius:8px}
    .stDataFrame{border:1px solid #3a342c}#MainMenu,footer{visibility:hidden}
    </style><div class="brand">SÄN <small>HAIR ATELIER</small></div>''',unsafe_allow_html=True)
    if 'api' not in st.session_state:st.session_state.api=SalonApi()
    api=st.session_state.api
    if 'me' not in st.session_state:
        st.title('Қайта оралуыңызбен.')
        st.write('Салонның күнделікті жұмысын бір жерден басқарыңыз.')
        with st.form('login'):
            login=st.text_input('Пошта немесе логин');password=st.text_input('Құпиясөз',type='password')
            submitted=st.form_submit_button('Кіру')
        if submitted:
            try:
                api.request('/auth/login','POST',{'login':login,'password':password})
                st.session_state.me=api.request('/bootstrap')['me'];st.rerun()
            except RuntimeError as e:st.error(str(e))
        st.stop()
    me=st.session_state.me
    if me['roleId'] not in (1,2):
        st.info('Бұл панель әкімші мен менеджерге арналған. Жеке кабинет негізгі сайтта қолжетімді.')
        st.link_button('Сайтқа өту',os.getenv('PUBLIC_SITE_URL','http://127.0.0.1:8018'))
        st.stop()
    with st.sidebar:
        st.markdown('### Жеке кеңістік');st.write(me['fullName'])
        page=st.radio('Бөлім',['Қызметтер','Қабылдаулар','Есептер'])
        st.link_button('Негізгі сайт',os.getenv('PUBLIC_SITE_URL','http://127.0.0.1:8018'))
        if st.button('Шығу'):
            try:api.request('/auth/logout','POST')
            except RuntimeError:pass
            del st.session_state.me;st.rerun()
    try:
        if 'notice' in st.session_state:st.success(st.session_state.pop('notice'))
        if page=='Қызметтер':
            st.title('Қызметтер мен бағалар.')
            left,right=st.columns([3,1]);search=left.text_input('Қызмет іздеу');max_price=right.number_input('Ең жоғары баға',min_value=0,value=1000000,step=1000)
            rows=api.request('/services',params={'search':search,'max_price':max_price})
            st.dataframe(pd.DataFrame([{'№':x['id'],'Қызмет':x['name'],'Бағасы, ₸':x['basePrice'],'Ұзақтығы, минут':x['durationMinutes'],'Белсенді':x['isActive']} for x in rows]),hide_index=True,width='stretch')
            cats=api.request('/public/catalog')['categories'];catmap={x['id']:x['name'] for x in cats}
            create,edit,remove=st.tabs(['Қызмет қосу','Өзгерту','Жою'])
            with create:
                with st.form('add_service',clear_on_submit=True):
                    c1,c2=st.columns(2);name=c1.text_input('Қызмет атауы');code=c2.text_input('Қызмет коды')
                    category=st.selectbox('Санат',list(catmap),format_func=lambda x:catmap[x])
                    price=st.number_input('Баға, ₸',min_value=0.0,max_value=1000000.0,step=500.0);duration=st.number_input('Ұзақтығы',min_value=5,max_value=600,value=30,step=5)
                    description=st.text_area('Сипаттамасы')
                    if st.form_submit_button('Қосу'):
                        api.request('/services','POST',dict(name=name,serviceCode=code,categoryId=category,basePrice=price,durationMinutes=duration,description=description,isActive=True))
                        st.session_state.notice='Қызмет қосылды.';st.rerun()
            with edit:
                if rows:
                    chosen=st.selectbox('Өзгертілетін қызмет',rows,format_func=lambda x:x['name'])
                    with st.form('edit_service'):
                        new_price=st.number_input('Жаңа баға, ₸',min_value=0.0,max_value=1000000.0,value=float(chosen['basePrice']))
                        active=st.checkbox('Белсенді қызмет',value=chosen['isActive'])
                        if st.form_submit_button('Сақтау'):
                            api.request('/services/'+str(chosen['id']),'PATCH',{'basePrice':new_price,'isActive':active});st.session_state.notice='Өзгерістер сақталды.';st.rerun()
            with remove:
                if rows:
                    chosen=st.selectbox('Жойылатын қызмет',rows,format_func=lambda x:x['name'])
                    approved=st.checkbox('Қызметті жоюды растаймын')
                    if st.button('Қызметті жою',disabled=not approved):
                        api.request('/services/'+str(chosen['id']),'DELETE');st.session_state.notice='Қызмет жойылды.';st.rerun()
        elif page=='Қабылдаулар':
            st.title('Күн тәртібі.')
            selected=st.date_input('Қабылдау күні',value=date.today());data=api.request('/bootstrap');users={u['id']:u['fullName'] for u in data['users']}
            states={'Booked':'Жоспарланған','Waiting':'Кезекте','InProgress':'Қызмет көрсетілуде','Completed':'Төлем күтілуде','Paid':'Төленген','Closed':'Аяқталған','Cancelled':'Бас тартылған','NoShow':'Келмеді'}
            rows=[{'Уақыты':a['startsAt'][11:16],'Клиент':users[a['clientId']],'Шебер':users[a['masterId']],'Күйі':states[a['status']]} for a in data['appointments'] if a['startsAt'].startswith(str(selected))]
            if rows:st.dataframe(pd.DataFrame(rows),hide_index=True,width='stretch')
            else:st.info('Бұл күні қабылдау жоқ.')
        else:
            st.title('Табыс пен сатылым.')
            a,b=st.columns(2);start=a.date_input('Бастап',value=date.today()-timedelta(days=29));end=b.date_input('Дейін',value=date.today())
            params={'from':str(start),'to':str(end)};r=api.request('/reports',params=params)
            a,b,c=st.columns(3);a.metric('Түскен түсім',f"{r['revenue']:,.0f} ₸");b.metric('Жалпы сатылым',f"{r['salesAmount']:,.0f} ₸");c.metric('Төлем қалдығы',f"{r['outstanding']:,.0f} ₸")
            df=pd.DataFrame(r['daily']).rename(columns={'revenue':'Түсім','salesAmount':'Сатылым','date':'Күні'})
            st.line_chart(df,x='Күні',y=['Түсім','Сатылым'],color=['#dac3a4','#877866'])
            st.download_button('CSV жүктеу',api.request('/reports/export',params=params),'SAN-report.csv','text/csv')
            st.download_button('Excel жүктеу',api.request('/reports/excel',params=params),'SAN-report.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    except RuntimeError as e:st.error(str(e))
