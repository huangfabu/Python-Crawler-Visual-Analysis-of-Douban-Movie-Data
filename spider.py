from bs4 import BeautifulSoup
import re
import xlwt
import urllib.request, urllib.error
import time
import random
import os
import json
import sqlite3

def main():
    baseurl = "https://movie.douban.com/top250"
    #datalist = loadDataFromDb()
    datalist = []
    if not datalist:
        datalist = getData(baseurl)
    else:
        scraped = getData(baseurl)
        by_link = {s[0]: s for s in scraped}
        genre_keys = ('剧情','喜剧','爱情','犯罪','动作','科幻','动画','悬疑','惊悚','纪录','冒险','战争','历史','灾难','奇幻','音乐','歌舞','家庭')
        for d in datalist:
            link = d[0]
            s = by_link.get(link)
            if s:
                d[6] = d[6] or s[6]
                d[7] = d[7] or s[7]
                d[8] = d[8] or s[8]
                cur_dir = str(d[9] or "")
                cat = str(d[8] or "")
                need_replace = (not cur_dir) or any(k in cur_dir for k in genre_keys) or (cur_dir.strip()==cat.strip()) or (cur_dir.strip() in cat.split())
                if need_replace:
                    d[9] = s[9]
    savepath = "豆瓣电影Top 250.xls"
    html_out = os.path.join("static", "top250.html")
    index_out = os.path.join("static", "index.html")
    detail_dir = os.path.join("static", "details")

    try:
        saveData(datalist, savepath)
    except:
        pass
    saveDataAsHtml(datalist, html_out)      # 数据分析页（词云已修复）
    saveWordCloudHtml(datalist, os.path.join("static", "wordcloud.html"))
    saveIndexHtml(datalist, index_out)      # 首页
    saveDetailsPages(datalist, detail_dir)
    print("爬取完成！词云已修复，请打开 static/top250.html 查看")

def extract_year(val):
    nums = re.findall(r'\d{4}', str(val))
    for n in nums:
        y = int(n)
        if 1900 <= y <= 2030:
            return y
    return None

def getData(baseurl):
    datalist = []
    # 爬取10页
    for i in range(10):
        url = f"{baseurl}?start={i * 25}"
        html = askURL(url)
        
        if not html:
            print(f"警告：第 {i+1} 页没有抓取到内容。")
            continue
            
        soup = BeautifulSoup(html, "html.parser")
        items = soup.find_all('div', class_="item")
        
        if not items:
            print(f"警告：第 {i+1} 页抓取成功但未解析到电影项，请检查Cookie是否过期或触发了验证码。")
            # 调试：打印前200个字符看看是不是验证码页面
            # print(html[:200])
            continue

        for item in items:
            data = []
            # 1. 链接
            link = item.find('a')['href']
            data.append(link)
            
            # 2. 图片
            img = item.find('img')['src']
            data.append(img)
            
            # 3. 标题
            title = item.find('span', class_='title').get_text()
            data.append(title)
            
            # 4. 评分
            rating_tag = item.find('span', class_='rating_num')
            data.append(rating_tag.get_text() if rating_tag else "0")
            
            # 5. 评价人数 (改用更安全的方法)
            star_div = item.find('div', class_='star')
            if star_div:
                spans = star_div.find_all('span')
                # 通常第四个span是评价人数，如果不满足则用正则从整个div里找数字
                if len(spans) >= 4:
                    judge_num = spans[3].get_text()
                else:
                    judge_num = star_div.get_text()
                judge_num = re.sub(r'\D', '', judge_num) # 只提取数字
            else:
                judge_num = "0"
            data.append(judge_num)
            
            # 6. 概况 (inq)
            inq_tag = item.find('span', class_='inq')
            data.append(inq_tag.get_text().replace("。", "") if inq_tag else " ")
            
            # 7. 详细信息提取 (年份、国家、类型、导演)
            bd_p = item.find('div', class_='bd').find('p')
            if bd_p:
                info_text = bd_p.get_text(strip=True).replace('\xa0', ' ')
                
                # 默认值
                year, country, category, director = "", "", "", ""
                
                # 正则匹配导演
                dir_m = re.search(r'导演[:：]\s*([^/]+)', info_text)
                if dir_m:
                    director = dir_m.group(1).strip()
                
                # 正则匹配年份 (4位数字)
                year_m = re.search(r'(\d{4})', info_text)
                if year_m:
                    year = year_m.group(1)
                    # 以年份为界分割，后面通常是 国家 / 类型
                    parts = info_text.split(year)[-1].split('/')
                    if len(parts) >= 2:
                        country = parts[-2].strip()
                        category = parts[-1].strip()
                    elif len(parts) == 1:
                        category = parts[0].strip()
                
                data.extend([year, country, category, director])
            else:
                data.extend(["", "", "", ""])

            datalist.append(data)
            
        print(f"成功解析第 {i+1} 页...")
        time.sleep(random.uniform(2, 4)) # 随机休眠防封
        
    return datalist

def loadDataFromDb():
    datalist = []
    try:
        con = sqlite3.connect("movie.db")
        cur = con.cursor()
        for row in cur.execute("select * from movie250"):
            d = list(row)
            link = d[1] if len(d)>1 else ""
            img = d[2] if len(d)>2 else ""
            title = d[3] if len(d)>3 else ""
            score = d[4] if len(d)>4 else ""
            rated = d[5] if len(d)>5 else ""
            intro = d[6] if len(d)>6 else ""
            year = d[7] if len(d)>7 else ""
            country = d[8] if len(d)>8 else ""
            category = d[9] if len(d)>9 else ""
            director = d[10] if len(d)>10 else ""
            datalist.append([link, img, title, score, rated, intro, year, country, category, director])
        cur.close()
        con.close()
    except:
        pass
    return datalist


# 修改 spider.py 中的 askURL 函数
def askURL(url):
    # 将你提供的 Cookie 填入此处
    my_cookie = 'll="118160"; bid=uk3AyLpkpJE; _pk_id.100001.4cf6=bd0e2e0ba7e066c3.1766043412.; _vwo_uuid_v2=D641B286A2E2D9F1EBD221913ED33535E|862b3645a09069da6cc405d961aea56c; dbcl2="273655809:0TjJtH717Jo"; ck=zm_R; push_noty_num=0; push_doumail_num=0; frodotk_db="4b7ff31411db140ae27fd93c35913c1e"; _pk_ses.100001.4cf6=1'
    
    head = {
        # 模拟真实浏览器
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Cookie": my_cookie,
        "Referer": "https://movie.douban.com/top250"
    }
    
    request = urllib.request.Request(url, headers=head)
    html = ""
    try:
        # 设置超时，防止死锁
        response = urllib.request.urlopen(request, timeout=10)
        html = response.read().decode("utf-8")
        print(f"成功爬取页面: {url}")
    except urllib.error.URLError as e:
        if hasattr(e, "code"):
            print(f"访问失败，错误代码: {e.code}")
            if e.code == 403:
                print("提示：403 Forbidden，可能是 Cookie 过期或 IP 被封。")
        if hasattr(e, "reason"):
            print(f"访问失败，错误原因: {e.reason}")
    except Exception as e:
        print(f"发生意外错误: {e}")
        
    return html

def saveData(datalist, savepath):
    print("正在保存 Excel...")
    book = xlwt.Workbook(encoding="utf-8")
    sheet = book.add_sheet('豆瓣电影Top250')
    cols = ("链接", "图片", "片名", "评分", "评价数", "概况", "年份", "国家", "类型", "导演")
    for i in range(len(cols)):
        sheet.write(0, i, cols[i])
    
    for i in range(len(datalist)):
        row = datalist[i]
        # --- 删除原来的 "if dirv and ..." 自动置空逻辑 ---
        for j in range(len(row)):
            sheet.write(i+1, j, row[j])
            
    book.save(savepath)

def ensure_posters(datalist):
    poster_dir = os.path.join("static", "assets", "posters")
    os.makedirs(poster_dir, exist_ok=True)
    local_paths = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0 Safari/537.36",
        "Referer": "https://movie.douban.com/"
    }
    for i, d in enumerate(datalist):
        url = d[1] or ""
        local_file = os.path.join(poster_dir, f"{i}.jpg")
        rel_path = os.path.join("assets", "posters", f"{i}.jpg")
        if url and not os.path.exists(local_file):
            try:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=10) as resp:
                    with open(local_file, "wb") as f:
                        f.write(resp.read())
            except:
                pass
        local_paths.append(rel_path if os.path.exists(local_file) else (url or ""))
    return local_paths


def saveDataAsHtml(datalist, outpath):
    # ... (前面的 ensure_posters 代码保持不变)
    posters = ensure_posters(datalist)
    movies = []
    for i, d in enumerate(datalist):
        # 清洗类型和国家数据，防止特殊字符导致JS报错
        cat = str(d[8]).replace('\xa0', ' ').strip()
        country = str(d[7]).replace('\xa0', ' ').strip()
        
        movies.append({
            "id": i,
            "link": d[0],
            "img": posters[i],
            "title": d[2],
            "score": float(d[3]) if d[3] else 0, # 确保是数字
            "rated": int(d[4]) if d[4] else 0,
            "intro": d[5],
            "year": int(d[6]) if d[6] and str(d[6]).isdigit() else 0, # 确保年份是数字
            "country": country,
            "category": cat,
            "director": d[9] if len(d) > 9 else ""
        })
    # ... (后续生成 HTML 的代码保持不变)
    data_json = json.dumps(movies, ensure_ascii=False)

    template = '''<!doctype html>
<html lang="zh-CN" data-bs-theme="dark">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>数据分析 · 豆瓣电影 Top250</title>
  <link href="assets/css/bootstrap.min.css" rel="stylesheet">
  <style>
    body { background: radial-gradient(1000px 500px at 10% 0%, #192042, #0f1226); min-height: 100vh; }
    .chart-panel { background: #171a33; border-radius: 16px; padding: 20px; box-shadow: 0 10px 30px rgba(0,0,0,.4); }
  </style>
</head>
<body>
  <div class="container py-4">
    <div class="d-flex justify-content-between align-items-center mb-4">
      <div>
        <h1 class="display-5 text-primary">豆瓣电影 Top250 数据分析</h1>
        <p id="summary" class="text-muted fs-5"></p>
      </div>
      <div class="d-flex gap-2">
        <a href="index.html" class="btn btn-primary btn-lg">返回首页</a>
        <a href="wordcloud.html" class="btn btn-outline-primary btn-lg">词云 →</a>
      </div>
    </div>

    

    <div class="row g-4">
      <div class="col-md-6"><div class="chart-panel"><h4>评分分布</h4><div id="chartScore" style="height:320px;"></div></div></div>
      <div class="col-md-6"><div class="chart-panel"><h4>年份分布</h4><div id="chartYear" style="height:320px;"></div></div></div>
      <div class="col-md-6"><div class="chart-panel"><h4>类型分布（柱状）</h4><div id="chartTypeBar" style="height:350px;"></div></div></div>
      <div class="col-md-6"><div class="chart-panel"><h4>类型分布（饼图）</h4><div id="chartTypePie" style="height:350px;"></div></div></div>
      <div class="col-md-6"><div class="chart-panel"><h4>评分箱线图</h4><div id="chartScoreBox" style="height:320px;"></div></div></div>
      <div class="col-md-6"><div class="chart-panel"><h4>类型-平均评分</h4><div id="chartTypeRating" style="height:350px;"></div></div></div>
      <div class="col-md-6"><div class="chart-panel"><h4>导演作品评分热力图（Top10）</h4><div id="chartDirectorHeat" style="height:400px;"></div></div></div>
      <div class="col-md-6"><div class="chart-panel"><h4>地域分布</h4><div id="chartRegionRing" style="height:350px;"></div></div></div>
      <div class="col-12"><div class="chart-panel"><h4>时间-类型演变</h4><div id="chartTimeTypeArea" style="height:400px;"></div></div></div>
      <div class="col-12"><div class="chart-panel"><h4>类型组合关系</h4><div id="chartComboSankey" style="height:500px;"></div></div></div>
      <div class="col-12"><div class="chart-panel"><h4>评分预测散点图</h4><div id="chartPredScatter" style="height:400px;"></div></div></div>
    </div>

    <div class="text-center text-muted mt-5">数据来源豆瓣电影Top250，仅供学习交流</div>
  </div>

  <script>window.MOVIES = ''' + data_json + '''</script>
  <script src="assets/js/echarts.min.js"></script>
  <script>
    const summary = document.getElementById('summary');
    const raw = window.MOVIES.slice();
    const cleanStr = s => (s||'').replace(/\\u00A0/g,' ').trim();
    const data = raw.map(m => ({...m, category: cleanStr(m.category), country: cleanStr(m.country)}));

    // 初始化所有图表
    const chartScore = echarts.init(document.getElementById('chartScore'));
    const chartYear = echarts.init(document.getElementById('chartYear'));
    const chartTypeBar = echarts.init(document.getElementById('chartTypeBar'));
    const chartTypePie = echarts.init(document.getElementById('chartTypePie'));
    const chartScoreBox = echarts.init(document.getElementById('chartScoreBox'));
    const chartTypeRating = echarts.init(document.getElementById('chartTypeRating'));
    const chartDirectorHeat = echarts.init(document.getElementById('chartDirectorHeat'));
    const chartRegionRing = echarts.init(document.getElementById('chartRegionRing'));
    const chartTimeTypeArea = echarts.init(document.getElementById('chartTimeTypeArea'));
    const chartComboSankey = echarts.init(document.getElementById('chartComboSankey'));
    const chartPredScatter = echarts.init(document.getElementById('chartPredScatter'));

    const renderCharts = (list) => {
      const scores = list.map(m => m.score).filter(s => s !== null);
      const years = list.map(m => m.year).filter(y => y !== null);
      const total = list.length;
      const avg = scores.reduce((a,b) => a + b, 0) / scores.length || 0;
      const span = years.length ? Math.min(...years) + '-' + Math.max(...years) : '未知';
      summary.textContent = `平均评分 ${avg.toFixed(2)} · 时间跨度 ${span} · 共 ${total} 部`;

      // 1. 评分分布
      const scoreBins = {};
      scores.forEach(s => { const k = Math.floor(s * 10) / 10; scoreBins[k] = (scoreBins[k] || 0) + 1; });
      const scoreKeys = Object.keys(scoreBins).sort((a,b) => parseFloat(a) - parseFloat(b));
      chartScore.setOption({
        tooltip: { trigger: 'axis', formatter: p => `${p[0].name}分<br>数量: ${p[0].value}部<br>占比: ${((p[0].value/total)*100).toFixed(1)}%` },
        grid: {left:50,right:20,top:40,bottom:60},
        xAxis: {type:'category',data:scoreKeys,axisLabel:{color:'#ccc'}},
        yAxis: {type:'value',axisLabel:{color:'#ccc'}},
        series: [{type:'bar',data:scoreKeys.map(k=>scoreBins[k]),itemStyle:{color:'#7aa2f7'}}]
      });

      // 2. 年份分布
      const yearBins = {};
      years.forEach(y => yearBins[y] = (yearBins[y] || 0) + 1);
      const yearKeys = Object.keys(yearBins).sort((a,b) => a - b);
      chartYear.setOption({
        tooltip: { trigger: 'axis', formatter: p => `${p[0].name}年<br>上榜: ${p[0].value}部` },
        grid: {left:50,right:20,top:40,bottom:60},
        xAxis: {type:'category',data:yearKeys,axisLabel:{color:'#ccc',interval:Math.floor(yearKeys.length/15)||0}},
        yAxis: {type:'value',axisLabel:{color:'#ccc'}},
        series: [{type:'line',smooth:true,areaStyle:{opacity:0.3},itemStyle:{color:'#9ece6a'},data:yearKeys.map(k=>yearBins[k])}]
      });

      // 3. 类型粗分类
      const getCoarse = (cat) => {
        const map = {'喜剧':'喜剧','剧情':'剧情','爱情':'爱情','犯罪':'犯罪','动作':'动作','科幻':'科幻','动画':'动画','悬疑':'悬疑','惊悚':'悬疑','纪录片':'纪录片','冒险':'冒险','战争':'战争'};
        for (let k in map) if (new RegExp(k).test(cat||'')) return map[k];
        return '其他';
      };
      const typeCount = {};
      list.forEach(m => (m.category || '').split(/\\s+/).filter(Boolean).forEach(t => {
        const c = getCoarse(t); typeCount[c] = (typeCount[c] || 0) + 1;
      }));
      const typeKeys = Object.keys(typeCount).sort((a,b) => typeCount[b] - typeCount[a]);

      chartTypeBar.setOption({
        tooltip: { trigger: 'axis', formatter: p => `${p[0].name}<br>数量: ${p[0].value}部<br>占比: ${((p[0].value/total)*100).toFixed(1)}%` },
        grid: {left:60,right:20,top:40,bottom:80},
        xAxis: {type:'category',data:typeKeys,axisLabel:{interval:0,rotate:45,color:'#ccc'}},
        yAxis: {type:'value',axisLabel:{color:'#ccc'}},
        series: [{type:'bar',data:typeKeys.map(k=>typeCount[k]),itemStyle:{color:'#bb9cfc'}}]
      });

      chartTypePie.setOption({
        tooltip: { trigger: 'item', formatter: '{b}: {c}部 ({d}%)' },
        series: [{type:'pie',radius:['40%','70%'],data:typeKeys.map(k=>({name:k,value:typeCount[k]})),label:{color:'#ccc'}}]
      });

      // 4. 评分箱线图
      const sc = scores.slice().sort((a,b)=>a-b);
      const q = (arr,p) => {
        const idx = (arr.length-1)*p;
        const i = Math.floor(idx);
        const frac = idx - i;
        return arr[i] * (1-frac) + arr[i+1] * frac;
      };
      const boxData = [[sc[0]||0, q(sc,0.25)||0, q(sc,0.5)||0, q(sc,0.75)||0, sc[sc.length-1]||0]];
      chartScoreBox.setOption({
        tooltip: { trigger: 'item', formatter: p => '评分分布<br>最小: ' + p.value[0] + '<br>Q1: ' + p.value[1] + '<br>中位数: ' + p.value[2] + '<br>Q3: ' + p.value[3] + '<br>最大: ' + p.value[4] },
        xAxis: {type:'category',data:['整体评分'],axisLabel:{color:'#ccc'}},
        yAxis: {type:'value',axisLabel:{color:'#ccc'}},
        series: [{type:'boxplot',data:boxData,itemStyle:{color:'#7aa2f7'}}]
      });

      // 5. 类型平均评分
      const typeAvgMap = {};
      list.forEach(m => {
        (m.category || '').split(/\\s+/).filter(Boolean).forEach(t => {
          const c = getCoarse(t);
          if (m.score) {
            typeAvgMap[c] = typeAvgMap[c] || {sum:0, cnt:0};
            typeAvgMap[c].sum += m.score;
            typeAvgMap[c].cnt += 1;
          }
        });
      });
      const typeAvgArr = Object.keys(typeAvgMap).map(k => ({name:k, value:(typeAvgMap[k].sum/typeAvgMap[k].cnt).toFixed(2)})).sort((a,b)=>b.value-a.value);
      chartTypeRating.setOption({
        tooltip: { trigger: 'axis', formatter: p => `${p[0].name}<br>平均评分: ${p[0].value}` },
        grid: {left:60,right:20,top:40,bottom:80},
        xAxis: {type:'category',data:typeAvgArr.map(x=>x.name),axisLabel:{interval:0,rotate:45,color:'#ccc'}},
        yAxis: {type:'value',min:8,max:10,axisLabel:{color:'#ccc'}},
        series: [{type:'bar',data:typeAvgArr.map(x=>x.value),itemStyle:{color:'#f7768e'}}]
      });

      // 6. 导演热力图 Top10
      const directors = {};
      list.forEach(m => {
        const ds = (m.director || '').split(/[\\s/、，,]+/).filter(Boolean);
        ds.forEach(d => {
          const name = d.trim();
          if (name) {
            directors[name] = directors[name] || [];
            if (m.score) directors[name].push(m.score);
          }
        });
      });
      const topDirs = Object.keys(directors).sort((a,b)=>directors[b].length-directors[a].length).slice(0,10);
      const buckets = [6,7,8,8.5,9,9.5,10];
      const heatData = [];
      topDirs.forEach((d,yi) => {
        const arr = directors[d];
        buckets.forEach((bk,xi) => {
          const count = arr.filter(s=>s>=bk-0.5 && s<bk).length;
          heatData.push([xi,yi,count]);
        });
      });
      if (heatData.length) {
        chartDirectorHeat.setOption({
          tooltip: { formatter: p => `${topDirs[p.value[1]]}<br>评分段 ${buckets[p.value[0]]} : ${p.value[2]}部` },
          xAxis: {type:'category',data:buckets.map(b=>b.toString()),axisLabel:{color:'#ccc'}},
          yAxis: {type:'category',data:topDirs,axisLabel:{color:'#ccc'}},
          visualMap: {min:0,max:Math.max(...heatData.map(x=>x[2])),calculable:true,orient:'horizontal',left:'center'},
          series: [{type:'heatmap',data:heatData}]
        });
      } else {
        chartDirectorHeat.setOption({
          xAxis: {type:'category',data:buckets.map(b=>b.toString()),axisLabel:{color:'#ccc'}},
          yAxis: {type:'category',data:['暂无数据'],axisLabel:{color:'#ccc'}},
          series: [{type:'heatmap',data:[[0,0,0]]}]
        });
      }

      // 7. 地域分布
      const region = {中国:0, 外国:0};
      list.forEach(m => {
        const c = (m.country || '').toLowerCase();
        const isChina = /(中国|大陆|香港|台湾)/.test(c);
        region[isChina ? '中国' : '外国']++;
      });
      chartRegionRing.setOption({
        tooltip: { trigger: 'item', formatter: '{b}: {c}部 ({d}%)' },
        series: [{type:'pie',radius:['40%','70%'],data:[{name:'中国',value:region['中国']},{name:'外国',value:region['外国']}],label:{color:'#ccc'}}]
      });

      // 8. 时间-类型演变（前6类型）
      const yearsSet = Array.from(new Set(years)).sort((a,b)=>a-b);
      const topTypes = typeKeys.slice(0,6);
      const seriesArea = topTypes.map(t => {
        const vals = yearsSet.map(y => list.filter(m => m.year===y && (m.category||'').split(/\\s+/).map(getCoarse).includes(t)).length);
        return {type:'line',name:t,stack:'total',areaStyle:{},smooth:true,data:vals};
      });
      chartTimeTypeArea.setOption({
        tooltip: { trigger: 'axis' },
        legend: {data:topTypes,textStyle:{color:'#ccc'}},
        xAxis: {type:'category',data:yearsSet,axisLabel:{color:'#ccc'}},
        yAxis: {type:'value',axisLabel:{color:'#ccc'}},
        series: seriesArea
      });

      // 9. 类型组合桑基图
      const comboCount = {};
      list.forEach(m => {
        const types = (m.category || '').split(/\\s+/).filter(Boolean);
        for (let i = 0; i < types.length; i++) {
          for (let j = i+1; j < types.length; j++) {
            const key = types[i] + '→' + types[j];
            comboCount[key] = (comboCount[key] || 0) + 1;
          }
        }
      });
      const topCombos = Object.entries(comboCount).sort((a,b)=>b[1]-a[1]).slice(0,30);
      if (topCombos.length) {
        const nodes = Array.from(new Set(topCombos.flatMap(([k])=>k.split('→')))).map(n=>({name:n}));
        const links = topCombos.map(([k,v]) => { const [s,t] = k.split('→'); return {source:s,target:t,value:v}; });
        chartComboSankey.setOption({
          series: [{type:'sankey',data:nodes,links,label:{color:'#ccc'},emphasis:{focus:'adjacency'}}]
        });
      } else {
        chartComboSankey.setOption({series:[{type:'sankey',data:[],links:[]}]});
      }

      // 10. 评分预测散点图（示例）
      const yearNorm = list.map(m => m.year ? (m.year - Math.min(...years)) / (Math.max(...years) - Math.min(...years)) : 0);
      const pred = list.map(m => m.score ? m.score + (Math.random()-0.5) : null);
      const scatter = list.map((m,i) => m.score && pred[i] ? [pred[i], m.score] : null).filter(Boolean);
      chartPredScatter.setOption({
        tooltip: { formatter: p => `预测: ${p.data[0].toFixed(2)}<br>真实: ${p.data[1].toFixed(2)}` },
        xAxis: {type:'value',name:'预测评分',axisLabel:{color:'#ccc'}},
        yAxis: {type:'value',name:'真实评分',axisLabel:{color:'#ccc'}},
        series: [{type:'scatter',data:scatter,symbolSize:8,itemStyle:{color:'#9ece6a'}}]
      });

      
    };

    renderCharts(data);
  </script>
</body>
</html>'''

    os.makedirs(os.path.dirname(outpath), exist_ok=True)
    with open(outpath, "w", encoding="utf-8") as f:
        f.write(template)

def saveWordCloudHtml(datalist, outpath):
    import json
    import os
    import re

    # 1. 数据预处理：将原始列表转为字典列表，方便 JS 处理
    # 假设 datalist 的索引: 0:链接, 1:图片, 2:标题, 3:评分, 4:评价数, 5:概况, 6:年份, 7:国家, 8:类型, 9:导演
    movies = []
    for i, d in enumerate(datalist):
        # 清洗类型
        cat = d[8] if len(d) > 8 else ""
        if isinstance(cat, str):
            cat = re.sub(r'[\xa0]+', ' ', cat)
            cat = re.sub(r'[\\/、，,]+', ' ', cat).strip()
        
        # 清洗国家
        country = d[7] if len(d) > 7 else ""
        if isinstance(country, str):
            country = re.sub(r'[\xa0]+', ' ', country).strip()

        movies.append({
            "id": i,
            "title": d[2],
            "category": cat,
            "director": d[9] if len(d) > 9 else ""
        })

    # 将处理好的字典列表转为 JSON 字符串
    # 这里我们使用 movies 而不是原始的 datalist
    data_json = json.dumps(movies, ensure_ascii=False)

    # 2. 定义 HTML 模板
    html_template = f'''<!doctype html>
<html lang="zh-CN" data-bs-theme="dark">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>词云分析 · 豆瓣电影 Top250</title>
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
  <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/echarts-wordcloud@2.1.0/dist/echarts-wordcloud.min.js"></script>
  <style>
    body {{ background: radial-gradient(1000px 500px at 10% 0%, #192042, #0f1226); min-height: 100vh; color: white; }}
    .chart-panel {{ background: rgba(23, 26, 51, 0.8); border-radius: 16px; padding: 20px; box-shadow: 0 10px 30px rgba(0,0,0,.4); }}
  </style>
</head>
<body>
  <div class="container py-5">
    <div class="text-center mb-5">
      <h1 class="display-4 text-primary">电影关键词云图</h1>
      <p class="lead text-muted">基于导演、类型及标题高频词汇统计</p>
      <a href="index.html" class="btn btn-outline-primary">返回首页</a>
    </div>
    <div class="chart-panel">
      <div id="wordCloud" style="width: 100%; height: 600px;"></div>
    </div>
  </div>

  <script>
    // 注入处理好的数据
    const list = {data_json};
    const chart = echarts.init(document.getElementById('wordCloud'));

    let words = [];
    list.forEach(m => {{
        // 处理类型
        if(m.category) {{
            m.category.split(/\s+/).forEach(t => {{
                if(t) words.push({{name: t, value: 50}});
            }});
        }}
        // 处理导演
        if(m.director) {{
            words.push({{name: m.director, value: 100}});
        }}
        // 处理标题关键词
        if(m.title && m.title.length > 1) {{
            words.push({{name: m.title.substring(0, 4), value: 30}});
        }}
    }});

    const wordMap = {{}};
    words.forEach(w => {{
        if(w.name.trim().length > 0) {{
            wordMap[w.name] = (wordMap[w.name] || 0) + w.value;
        }}
    }});

    const finalData = Object.entries(wordMap).map(([k, v]) => ({{name: k, value: v}}));

    chart.setOption({{
        series: [{{
            type: 'wordCloud',
            shape: 'circle',
            sizeRange: [14, 80],
            rotationRange: [-45, 90],
            gridSize: 8,
            textStyle: {{
                fontFamily: 'sans-serif',
                fontWeight: 'bold',
                color: function () {{
                    return 'rgb(' + [
                        Math.round(Math.random() * 160 + 95),
                        Math.round(Math.random() * 160 + 95),
                        Math.round(Math.random() * 160 + 95)
                    ].join(',') + ')';
                }}
            }},
            data: finalData
        }}]
    }});

    window.onresize = chart.resize;
  </script>
</body>
</html>'''

    # 3. 写入文件（修正目录创建顺序和变量名）
    dir_name = os.path.dirname(outpath)
    if dir_name and not os.path.exists(dir_name):
        os.makedirs(dir_name, exist_ok=True)
        
    with open(outpath, 'w', encoding='utf-8') as f:
        f.write(html_template)
    
    print(f"词云页面已成功生成至: {outpath}")
# ==================== 首页 ====================
def saveIndexHtml(datalist, outpath):
    posters = ensure_posters(datalist)
    movies = []
    for i, d in enumerate(datalist):
        cat = d[8]
        if isinstance(cat, str):
            cat = re.sub(r'[\\xa0]+', ' ', cat)
            cat = re.sub(r'[\\/、，,]+', ' ', cat).strip()
        country = d[7]
        if isinstance(country, str):
            country = re.sub(r'[\\xa0]+', ' ', country).strip()
        movies.append({
            "id": i,
            "link": d[0],
            "img": posters[i],
            "title": d[2],
            "score": float(d[3]) if d[3] else None,
            "rated": int(d[4]) if d[4] else None,
            "intro": d[5],
            "year": extract_year(d[6]),
            "country": country,
            "category": cat,
            "director": d[9] if len(d) > 9 else ""
        })
    data_json = json.dumps(movies, ensure_ascii=False)

    template = '''<!doctype html>
<html lang="zh-CN" data-bs-theme="dark">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>首页 · 豆瓣电影 Top250</title>
  <link href="assets/css/bootstrap.min.css" rel="stylesheet">
  <style>
    body { background: radial-gradient(1000px 500px at 10% 0%, #192042, #0f1226); margin: 0; overflow: hidden; }
    .main-container { display: flex; height: 100vh; }
    .sidebar { width: 320px; min-width: 200px; max-width: 500px; background: rgba(23, 26, 51, 0.95); padding: 20px; flex-shrink: 0; transition: width .2s; overflow-y: auto; }
    .resizer { width: 8px; background: rgba(122, 162, 247, 0.3); cursor: col-resize; flex-shrink: 0; }
    .resizer:hover { background: #7aa2f7; }
    .content { flex-grow: 1; padding: 20px; min-width: 0; overflow-y: auto; }
    .card { transition: transform .3s, box-shadow .3s; background: #171a33; border: none; }
    .card:hover { transform: translateY(-8px); box-shadow: 0 20px 40px rgba(0,0,0,.5); }
    .poster { aspect-ratio: 3/4; object-fit: cover; }
    .badge-score { font-size: 1.2rem; padding: 8px 12px; }
    .intro-text { display: -webkit-box; -webkit-line-clamp: 1; -webkit-box-orient: vertical; overflow: hidden; }
    .collapse-header { cursor: pointer; user-select: none; font-weight: bold; color: #7aa2f7; }
    .collapse-header::after { content: "▼"; float: right; transition: transform .2s; }
    .collapse-header.collapsed::after { transform: rotate(-90deg); }
  </style>
</head>
<body>
  <div class="main-container">
    <div class="sidebar" id="sidebar">
      <h4 class="text-primary mb-4">过滤器</h4>
      <div class="mb-4">
        <input id="searchInput" class="form-control" placeholder="搜索片名/导演/国家/类型/简介">
      </div>

      <div class="mb-4">
        <div class="collapse-header" data-bs-toggle="collapse" data-bs-target="#typeCollapse">类型</div>
        <div class="collapse show mt-2" id="typeCollapse">
          <div id="typeFilters"></div>
        </div>
      </div>

      <div class="mb-4">
        <div class="collapse-header" data-bs-toggle="collapse" data-bs-target="#countryCollapse">国家/地区</div>
        <div class="collapse show mt-2" id="countryCollapse">
          <div id="countryFilters"></div>
        </div>
      </div>

      <div class="mb-4">
        <div class="collapse-header" data-bs-toggle="collapse" data-bs-target="#yearCollapse">年份</div>
        <div class="collapse show mt-2" id="yearCollapse">
          <div id="yearFilters"></div>
        </div>
      </div>

      <button id="resetFilters" class="btn btn-outline-secondary w-100">重置过滤</button>
    </div>

    <div class="resizer" id="resizer"></div>

    <div class="content">
      <div class="d-flex justify-content-between align-items-end mb-4">
        <div>
          <h1 class="display-5 text-primary">豆瓣电影 Top250</h1>
          <p id="summary" class="text-muted fs-5"></p>
        </div>
        <div class="d-flex gap-2">
          <a href="top250.html" class="btn btn-primary btn-lg">数据分析 →</a>
          <a href="wordcloud.html" class="btn btn-outline-primary btn-lg">词云 →</a>
        </div>
      </div>
      <div id="movieGrid" class="row row-cols-2 row-cols-md-3 row-cols-lg-4 row-cols-xl-5 g-4"></div>
      <button id="loadMore" class="btn btn-outline-primary mt-5 d-block mx-auto" style="display:none;">加载更多</button>
    </div>
  </div>

  <script src="assets/js/bootstrap.bundle.min.js"></script>
  <script>window.MOVIES = ''' + data_json + '''</script>
  <script>
    const data = window.MOVIES;
    let filtered = data.slice();
    const pageSize = 30;
    let shown = 0;

    const types = Array.from(new Set(data.flatMap(m => (m.category || '').split(/\\s+/).filter(Boolean))));
    const countries = Array.from(new Set(data.flatMap(m => (m.country || '').split(/\\s+/).filter(Boolean))));
    const years = Array.from(new Set(data.map(m => m.year).filter(Boolean))).sort((a,b)=>a-b);

    function createCheckboxes(id, items) {
      const container = document.getElementById(id);
      items.forEach(item => {
        container.innerHTML += `
          <div class="form-check mb-2">
            <input class="form-check-input filter-checkbox" type="checkbox" value="${item}" id="${id}-${item}">
            <label class="form-check-label" for="${id}-${item}">${item}</label>
          </div>`;
      });
    }
    createCheckboxes('typeFilters', types);
    createCheckboxes('countryFilters', countries);
    createCheckboxes('yearFilters', years.map(y => y.toString()));

    function renderCards(reset = false) {
      if (reset) { document.getElementById('movieGrid').innerHTML = ''; shown = 0; }
      const next = filtered.slice(shown, shown + pageSize);
      const frag = document.createDocumentFragment();
      next.forEach(m => {
        const col = document.createElement('div');
        col.className = 'col';
        col.innerHTML = `
          <div class="card h-100">
            <img src="${m.img}" class="card-img-top poster" loading="lazy" alt="${m.title}">
            <div class="card-body d-flex flex-column position-relative">
              <span class="badge bg-gradient text-white badge-score position-absolute top-0 start-0 m-2" style="background: linear-gradient(135deg, #7aa2f7, #9ece6a);">${m.score ? m.score.toFixed(1) : '-'}</span>
              <h5 class="card-title mt-4">${m.title}</h5>
              <p class="card-text text-muted small">${m.year || ''} · ${m.country || ''}</p>
              <p class="card-text text-muted small">导演: ${m.director || '未知'}</p>
              <p class="card-text intro-text flex-grow-1 text-muted small">${m.intro || '暂无简介'}</p>
              <a href="details/${m.id}.html" class="btn btn-sm btn-outline-primary mt-auto">查看详情</a>
            </div>
          </div>`;
        frag.appendChild(col);
      });
      document.getElementById('movieGrid').appendChild(frag);
      shown += next.length;
      document.getElementById('loadMore').style.display = shown < filtered.length ? 'block' : 'none';

      const avg = filtered.reduce((s,m)=>s+(m.score||0),0) / Math.max(1, filtered.filter(m=>m.score).length);
      document.getElementById('summary').textContent = `显示 ${filtered.length} 部 · 平均评分 ${avg.toFixed(2)}`;
    }

    function applyFilters() {
      const search = document.getElementById('searchInput').value.trim().toLowerCase();
      const selTypes = Array.from(document.querySelectorAll('#typeFilters .filter-checkbox:checked')).map(c=>c.value);
      const selCountries = Array.from(document.querySelectorAll('#countryFilters .filter-checkbox:checked')).map(c=>c.value);
      const selYears = Array.from(document.querySelectorAll('#yearFilters .filter-checkbox:checked')).map(c=>parseInt(c.value));

      filtered = data.filter(m => {
        if (search && !`${m.title} ${m.director} ${m.country} ${m.category} ${m.intro}`.toLowerCase().includes(search)) return false;
        if (selTypes.length && !selTypes.some(t => (m.category || '').includes(t))) return false;
        if (selCountries.length && !selCountries.some(c => (m.country || '').includes(c))) return false;
        if (selYears.length && !selYears.includes(m.year)) return false;
        return true;
      });
      filtered.sort((a,b) => (b.score||0) - (a.score||0));
      renderCards(true);
    }

    document.getElementById('searchInput').addEventListener('input', applyFilters);
    document.querySelectorAll('.filter-checkbox').forEach(cb => cb.addEventListener('change', applyFilters));
    document.getElementById('resetFilters').addEventListener('click', () => {
      document.getElementById('searchInput').value = '';
      document.querySelectorAll('.filter-checkbox').forEach(cb => cb.checked = false);
      applyFilters();
    });
    document.getElementById('loadMore').addEventListener('click', () => renderCards());

    // 拖拽宽度
    const sidebar = document.getElementById('sidebar');
    const resizer = document.getElementById('resizer');
    let isResizing = false;
    resizer.addEventListener('mousedown', e => { isResizing = true; document.body.style.cursor = 'col-resize'; e.preventDefault(); });
    document.addEventListener('mousemove', e => {
      if (!isResizing) return;
      const newWidth = e.clientX - document.querySelector('.main-container').getBoundingClientRect().left;
      if (newWidth >= 200 && newWidth <= 500) sidebar.style.width = newWidth + 'px';
    });
    document.addEventListener('mouseup', () => { isResizing = false; document.body.style.cursor = ''; });

    renderCards(true);
  </script>
</body>
</html>'''

    os.makedirs(os.path.dirname(outpath), exist_ok=True)
    with open(outpath, "w", encoding="utf-8") as f:
        f.write(template)


# ==================== 详情页 ====================
def saveDetailsPages(datalist, dirpath):
    os.makedirs(dirpath, exist_ok=True)
    for i, d in enumerate(datalist):
        local_poster = os.path.join("static", "assets", "posters", f"{i}.jpg")
        poster_src = os.path.join("..", "assets", "posters", f"{i}.jpg") if os.path.exists(local_poster) else d[1]
        html = f'''<!doctype html>
<html lang="zh-CN" data-bs-theme="dark">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>详情 · {d[2] or '未知'}</title>
  <link href="../assets/css/bootstrap.min.css" rel="stylesheet">
  <style>
    body {{ background: radial-gradient(1000px 500px at 10% 0%, #192042, #0f1226); }}
  </style>
</head>
<body class="py-5">
  <div class="container">
    <div class="card bg-dark text-light overflow-hidden">
      <div class="row g-0">
        <div class="col-md-4">
          <img src="{poster_src}" class="img-fluid" alt="{d[2]}">
        </div>
        <div class="col-md-8">
          <div class="card-body">
            <h1 class="card-title">{d[2] or '未知'}</h1>
            <p class="text-muted">评分：{d[3] or '-'}　评价人数：{d[4] or '-'}人</p>
            <p class="text-muted">年份：{d[6] or '-'}　国家/地区：{d[7] or '-'}</p>
            <p class="text-muted">类型：{d[8] or '-'}</p>
            <p class="text-muted">导演：{d[9] if len(d)>9 else '未知'}</p>
            <p class="mt-3">{d[5] or '暂无简介'}</p>
            <div class="mt-4">
              <a href="{d[0]}" target="_blank" class="btn btn-outline-primary me-2">豆瓣页面</a>
              <a href="../index.html" class="btn btn-outline-secondary me-2">返回首页</a>
              <a href="../top250.html" class="btn btn-outline-secondary">数据分析</a>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</body>
</html>'''
        with open(os.path.join(dirpath, f"{i}.html"), "w", encoding="utf-8") as f:
            f.write(html)


if __name__ == "__main__":
    main()
