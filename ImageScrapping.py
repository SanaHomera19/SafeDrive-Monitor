from icrawler.builtin import BingImageCrawler         
classes=['person yawning without specticals']
number=100
for c in classes:
    bing_crawler=BingImageCrawler(storage={'root_dir':f'persons/{c.replace(" ",".")}'}) 
    bing_crawler.crawl(keyword=c,filters=None,max_num=number,offset=0)
