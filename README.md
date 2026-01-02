# Python爬取豆瓣电影top250 使用flask框架可视化数据

## 环境配置
Anaconda 创建环境：\
`conda create -n douban_env python=3.8`

安装依赖包：\
`pip install jieba matplotlib wordcloud pillow numpy flask -i https://pypi.tuna.tsinghua.edu.cn/simple`

`pip install requests pymysql lxml pandas sqlalchemy -i https://pypi.tuna.tsinghua.edu.cn/simple`

`pip install beautifulsoup4`

## 运行
`python spider.py`

`python app.py`

##项目技术栈：`Flask框架、Echarts、WordCloud、SQLite`

##环境：`Python3`

## 目录结构说明




│  app.py				----- flask框架 文件

│  movie.db				----- 数据库

│  README.md

│  requirements.txt		----- 依赖包环境版本

│  spider.py			----- 爬取数据 文件

│  testCloud.py			----- 词云生成 文件

├─static				----- 静态页面

├─templates				----- HTML页面

└─venv					----- 虚拟环境



## 页面展示
![index](./static/assets/img/page/index.png)
![movie](./static/assets/img/page/movie.png)
![score](./static/assets/img/page/score.png)
![wordcloud](./static/assets/img/page/wordcloud.png)




