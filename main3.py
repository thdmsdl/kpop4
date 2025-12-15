import streamlit as st
import pandas as pd
import seaborn as sns
import altair as alt
import plotly.express as px
import matplotlib.pyplot as plt
from wordcloud import WordCloud
from konlpy.tag import Okt
from collections import Counter
import requests
from matplotlib import font_manager
import re
import urllib
from datetime import datetime
import json


st.set_page_config(layout = 'wide', page_title = 'k팝 데몬 헌터스 분석')

font_path = "Pretendard-Regular.ttf "
font_manager.fontManager.addfont(font_path)
font_prop = font_manager.FontProperties(fname=font_path)
plt.rcParams['font.family'] = font_prop.get_name()
plt.rcParams['axes.unicode_minus'] = False

st.title("K팝 데몬 헌터스 - 팬덤 형성의 핵심 요인 분석을 통한 인사이트 제시")
st.write("학번: C321026  이름: 문소은")
st.markdown("""
    **Steamlit 애플리케이션 설명서**
1.	사이드 바를 열어서 케데헌 또는 케이팝 데몬 헌터스, K팝 데몬 헌터스를 검색한다.
(세개를 모두 검색해본 결과 **케데헌**이라는 키워드가 가장 많이 나왔기에 **케데헌**을 검색하고 많은 표본을 위해 **50개이상**로 키워드를 추출하는 걸 추천)
2.	다음부턴 **텍스트 분석 탭, 그래프 분석 탭, 네트워크 분석 탭**을 순서대로 누르면서 키워드에 대한 다양한 시각적 자료를 보고 밑에 제시된 인사이트를 본다.

    """)
st.divider()



client_id = "3A4hlNtBGyK5w3Bz1dGN"
client_secret = "AFL2Lc_ONJ"


st.sidebar.header("데이터 수집 설정")
query = st.sidebar.text_input("검색어", value="케데헌")
target_count = st.sidebar.slider("수집 기사 수", 10, 100, 50)


if st.sidebar.button("데이터 수집 시작"):

    encText = urllib.parse.quote(query)
    display = 100  
    results = []
    
    encText = urllib.parse.quote(query)
    
    for idx in range(1, target_count + 1, display):
        url = "https://openapi.naver.com/v1/search/news?query=" + encText \
             + f"&display={display}&start={idx}&sort=sim"
        
        request = urllib.request.Request(url)
        request.add_header("X-Naver-Client-Id", client_id)
        request.add_header("X-Naver-Client-Secret", client_secret)
        
        response = urllib.request.urlopen(request)
        rescode = response.getcode()
        
        if rescode == 200:
            response_body = response.read()
            response_dict = json.loads(response_body.decode('utf-8'))
            items = response_dict['items']

            results = results + items


    df = pd.DataFrame()
    remove_tags = re.compile(r'<.*?>')

    final_items = results[:target_count]

    for item in final_items:
        title_clean = re.sub(remove_tags, '', item['title'])
        desc_clean = re.sub(remove_tags, '', item['description'])
        
       
        pubDate_clean = datetime.strptime(item['pubDate'], "%a, %d %b %Y %H:%M:%S +0900")
        
        new_data = pd.DataFrame(
            data={
                'title': title_clean,
                'description': desc_clean,
                'pubDate': pubDate_clean
            },
            index=[0]
        )
        
   
        df = pd.concat([df, new_data], ignore_index=True)

    st.session_state['news_df'] = df
    df.to_csv('news_data.csv', index=False, encoding='utf-8-sig')
    
    st.sidebar.success(f"수집 완료! 총 {len(df)}건")
    

    st.subheader("수집된 기사 목록")
    st.dataframe(df)
    
    
    
    
    

if 'news_df' not in st.session_state:
    df = pd.read_csv('news_data.csv')
    df['pubDate'] = pd.to_datetime(df['pubDate'])
    st.session_state['news_df'] = df
else:
    df = st.session_state['news_df']


tab1, tab2, tab3 = st.tabs(["텍스트 분석", "그래프 분석", "네트워크 분석"])


with tab1:
    st.subheader("뉴스 키워드 분석 (WordCloud)")
    st.markdown("""
    **기사에서 제일 많이 추출되는 케이팝 데몬 헌터스, 케데헌 등은 분석에서 제외함(고유명사로 취급)**
    """)
    st.markdown("""
    **또한 사람 이름이나 자주 나오는 동사 등은 불용어로 취급**
    """)
    
    all_text = " ".join(df['title'] + " " + df['description'])

    okt = Okt()
    nouns = okt.nouns(all_text)
    with open('stopwords.txt', 'r', encoding='utf-8') as f:
        stopwords = f.read().splitlines()
    
    stopwords = set(stopwords)
    custom_stops = ['케데헌', 'K팝', '데몬', '헌터스', '넷플릭스', '뉴스', '기사', '공개', '예정']
    stopwords.update(custom_stops)

    clean_nouns = [n for n in nouns if len(n) > 1 and n not in stopwords]
    
    wc = WordCloud(
        font_path="Pretendard-Regular.ttf ",
        background_color="white",
        width=800,
        height=600,
        max_words=100
    )
    
    wc.generate(" ".join(clean_nouns))
    

    fig = plt.figure(figsize=(10, 8))
    plt.imshow(wc, interpolation='bilinear')
    plt.axis('off') 
    st.pyplot(fig)
    
    st.markdown("#### 상위 키워드 Top 10")
    count = Counter(clean_nouns)
    top10 = pd.DataFrame(count.most_common(10), columns=['키워드', '빈도수'])
    st.dataframe(top10)
    
    
    
with tab2:
    st.subheader("데이터 기반 인사이트 도출")
    st.markdown("""
    **분석 목표:** 팬덤 형성의 핵심 요인을 파악하기 위해 **시계열 트렌드**와 **핵심 키워드 점유율**을 분석합니다.
    """)
    
    col1, col2 = st.columns(2)
    

    daily_counts = df.groupby(df['pubDate'].dt.date).size().reset_index(name='counts')
    daily_counts.columns = ['date', 'counts']
    daily_counts['date'] = pd.to_datetime(daily_counts['date']) # Altair용 변환
    

    count = Counter(clean_nouns)
    top20 = pd.DataFrame(count.most_common(20), columns=['키워드', '빈도수'])

    with col1:
        st.markdown("##### 1. 화제성 변화 추이 (Timing)")
        st.write("언제 팬덤의 관심이 급증했는지 분석합니다.")
        
        chart = alt.Chart(daily_counts).mark_line(point=True).encode(
            x=alt.X('date:T', title='날짜', axis=alt.Axis(format='%m-%d')),
            y=alt.Y('counts:Q', title='기사/반응 수'),
            tooltip=['date', 'counts']
        ).properties(width=400, height=300).interactive()
        
        st.altair_chart(chart, use_container_width=True)
        
        st.info("★ **Insight**: 특정 날짜에 반응이 급증한 것은 케데헌이 골든글로브 후보로 선정되면서 관심도가 높아졌음을 시사합니다..")


    with col2:
        st.markdown("##### 2. 팬덤 형성 핵심 키워드 (Factor)")
        st.write("어떤 요소(음악, 배우, 스토리 등)가 언급되는지 확인합니다.")
        

        chart_type = st.radio("차트 타입 선택", ["막대 그래프 (Seaborn)", "파이 차트 (Plotly)"], horizontal=True)
        
        if chart_type == "막대 그래프 (Seaborn)":
            fig_sns, ax = plt.subplots(figsize=(10, 6))
            sns.barplot(data=top20, x='빈도수', y='키워드', palette='viridis', ax=ax)
            ax.set_title("상위 20개 핵심 키워드")
            st.pyplot(fig_sns)
            
        else: 
            fig_ply = px.pie(top20, values='빈도수', names='키워드', title='키워드 점유율 분석')
            fig_ply.update_traces(textposition='inside', textinfo='percent+label')
            st.plotly_chart(fig_ply, use_container_width=True)

        st.success("""★**Insight1**: '케데헌이 걸그룹을 주제로 한 애니메이션이다 보니 상위키워드가 **여성, 케이팝**이 되어있다.""")
        st.success("""
        ★**Insight2**: '한국을 소재로 한 **케데헌**의 미국인인 갑독이 옥관문화훈장을 수상함으로써 관심이 쏠렸을 가능성이 있다.'
        """)
        st.success("""
        ★**Insight3**: '또한 우리 나라에서 인기가 많은 박찬욱이 키워드에 포함되어 영화 마니아 층에서 팬덤이 형성되었을 가능성도 있다.'
        """)
        st.success("""
        ★**Insight4**: '위와 같은 맥락으로 **빌보드, kpop, 골든(ost 제목)**으로 알 수 있듯이 kpop을 주제로 한 컨텐츠임을 넘어 ost가 **빌보드**에 오르는 등 케데헌이 **kpop의 한 부분**이 되었음을 알 수 있다 -> 그에 따른 거대한 팬덤 생성.'
        """)


import networkx as nx
from itertools import combinations


with tab3:
    st.subheader("키워드 동시출현 네트워크")
    st.write("기사 내에서 **함께 자주 등장하는 단어**들을 연결하여 의미 구조를 파악합니다.")

 
    edges = []
    
    for index, row in df.iterrows():
        text = row['title'] + " " + row['description']
        nouns = okt.nouns(text)

        selected_nouns = [n for n in nouns if len(n) > 1 and n not in stopwords]

        if len(selected_nouns) > 1:
            pairs = list(combinations(selected_nouns, 2))
            edges.extend(pairs)

    edge_counts = Counter(edges)
    
    top_edges = edge_counts.most_common(60)
    
    G = nx.Graph()
    
    for (n1, n2), weight in top_edges:
        G.add_edge(n1, n2, weight=weight)

    fig_net, ax_net = plt.subplots(figsize=(12, 10))

    pos = nx.spring_layout(G, k=2, iterations=100)

    node_sizes = [G.degree(n) * 300 for n in G.nodes()]
    
    nx.draw_networkx(
        G, pos,
        font_family=font_prop.get_name(), 
        font_size=13,
        node_size=node_sizes,
        node_color="skyblue",
        edge_color="gray",
        alpha=0.7,
        ax=ax_net,
        width =2
    )
    
    plt.axis('off')
    st.pyplot(fig_net)
    
    st.info("**Guide**: 중심에 위치한 키워드들이 여론을 주도하는 핵심 주제입니다. 끼리끼리 뭉친 그룹(클러스터)은 연관된 세부 이슈를 나타냅니다.")
    st.success("**Insight1**: 오른쪽 네트워크 망은 케이팝과 관련되어 **걸그룹, 포브스, 골든글로브 후보** 등 케데헌이 관심을 끌게된 화제들이 뭉쳐져있다..")
    st.success("**Insight2**: 왼쪽에는 **빌보드, 앨범차트** 등 케데헌의 OST가 큰 인기를 끌었음을 알려주는 키워드들이 모여있다. 이로써 케데헌은 단순 애니메이션을ㄹ 넘어서 **빌보드에 올라갈 정도의 팬덤**을 가지고 그만큼의 파급력이 있다는 걸 알 수 있디(스트레이키즈는 빌보드에 올라간 유명한 한국의 보이그룹이다).")







st.divider()
with st.expander("수집된 원본 데이터 보기"):
    st.dataframe(df)