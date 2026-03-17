import pickle

with open('anomaly_detection_cache.pkl', 'rb') as f:
    cache = pickle.load(f)

print(f"缓存中all_results包含: {len(cache['all_results'])} 个结果")
print(f"缓存中significant包含: {len(cache['significant'])} 个异常")
