#-*- codeing = utf-8 -*-
#@Time : 2020/3/7 19:38
#@Author : lzz
#@File : testCloud.py
#@Software: PyCharm


import os
import jieba
from matplotlib import pyplot as plt
from wordcloud import WordCloud
from PIL import Image
import numpy as np
import sqlite3


con = sqlite3.connect('movie.db')
cur = con.cursor()

cats = []
for row in cur.execute('select category from movie250'):
    if row and row[0]:
        cats.append(str(row[0]))

intros = []
for row in cur.execute('select introduction from movie250'):
    if row and row[0]:
        intros.append(str(row[0]))

cur.close()
con.close()

cat_text = ' '.join(jieba.cut(' '.join(cats)))
intro_text = ' '.join(jieba.cut(' '.join(intros)))


mask_img = Image.open('static/assets/img/tree.jpg')
mask_array = np.array(mask_img)

font_candidates = [
    r'C:\Windows\Fonts\msyh.ttc',
    r'C:\Windows\Fonts\SimHei.ttf',
    r'C:\Windows\Fonts\simhei.ttf'
]
font_path = next((f for f in font_candidates if os.path.exists(f)), None)

wc = WordCloud(background_color='white', mask=mask_array, font_path=font_path) if font_path \
     else WordCloud(background_color='white', mask=mask_array)


wc.generate(cat_text)
plt.figure(figsize=(12, 9))
plt.imshow(wc)
plt.axis('off')
plt.savefig('static/assets/img/category.jpg', dpi=500)
plt.close()

wc.generate(intro_text if intro_text.strip() else cat_text)
plt.figure(figsize=(12, 9))
plt.imshow(wc)
plt.axis('off')
plt.savefig('static/assets/img/test.jpg', dpi=500)
plt.close()

