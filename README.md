# pybotfinder

微博社交机器人检测工具包，使用账号资料与最多30条本人微博，通过随机森林输出机器人类别得分。

**0.4.0（2026-12-11）**：更新机器人与人类账号列表，补充10个语言特征，并将重新训练的56维默认模型直接包含在安装包中。

## 安装与升级

```bash
python -m pip install --upgrade pybotfinder
```

本版支持Python 3.9–3.13。模型运行依赖匹配的scikit-learn 1.6.1及jieba 0.42.1，安装包会自动安装相应依赖。无需自行下载模型文件。

## 快速开始

```python
from pybotfinder import BotPredictor

predictor = BotPredictor(cookie="YOUR_WEIBO_COOKIE")
result = predictor.predict_from_user_id("1042567781")
print(result["prediction"]["label_name"])
print(result["prediction"]["bot_score"])
```

```bash
pybotfinder-predict --user-id 1042567781 --cookie "YOUR_WEIBO_COOKIE"
```

`BotPredictor()`及命令行预测均默认使用包内新模型；如需自定义模型，可传入`model_path`或`--model`。标签1为机器人类，标签0为非机器人类（包含个人与机构）。`bot_score`是模型评分，不能单独作为账号身份或操纵行为的认定。

## 训练数据

当前模型使用**10,804个账号**：机器人类5,299个，非机器人类5,505个。

| 列表 | 账号数 | 样本定位 |
| --- | ---: | --- |
| [bot.txt](https://github.com/mengxiao2000/pybotfinder/blob/main/account_list/bot.txt) | 4,774 | 原有机器人/营销账号样本 |
| [government.txt](https://github.com/mengxiao2000/pybotfinder/blob/main/account_list/government.txt) | 597 | 政府机构账号 |
| [media.txt](https://github.com/mengxiao2000/pybotfinder/blob/main/account_list/media.txt) | 747 | 媒体账号 |
| [influencer.txt](https://github.com/mengxiao2000/pybotfinder/blob/main/account_list/influencer.txt) | 931 | 影响者账号 |
| [human.txt](https://github.com/mengxiao2000/pybotfinder/blob/main/account_list/human.txt) | 2,730 | 原有人类发布账号样本 |
| [bot_20261211.txt](https://github.com/mengxiao2000/pybotfinder/blob/main/account_list/bot_20261211.txt) | 525 | 协调的自动化营销账号 |
| [human_20261211.txt](https://github.com/mengxiao2000/pybotfinder/blob/main/account_list/human_20261211.txt) | 500 | 实时推文中逐账号检查的人类账号 |

新增账号通过AI助手逐账号阅读公开内容进行定性复核，bot类保留疑似协调传播的研究标签。更详细的来源说明见[账号列表](https://github.com/mengxiao2000/pybotfinder/tree/main/account_list)。

账号列表也包含在Python包内：

```python
from importlib.resources import files
uids = files("pybotfinder").joinpath("account_lists/bot_20261211.txt").read_text().split()
```

## 训练特征

模型使用**56个特征**：10个资料特征、原有36个微博特征及新增10个词性统计特征。

### Profile-level特征 (10个)

| 特征名称 | 描述 | 类型 |
|---------|------|------|
| `screen_name_length` | 昵称长度 | 数值 |
| `screen_name_digit_count` | 昵称中数字数量 | 数值 |
| `description_length` | 描述长度 | 数值 |
| `description_has_sensitive_word` | 描述中是否包含敏感词 | 二值 (0/1) |
| `gender_n` | 性别（未知=1，其他=0） | 二值 (0/1) |
| `followers_count` | 粉丝数 | 数值 |
| `friends_count` | 关注数 | 数值 |
| `followers_friends_ratio` | 粉丝/关注比例 | 数值 |
| `statuses_count` | 微博总数 | 数值 |
| `is_default_avatar` | 是否使用默认头像 | 二值 (0/1) |

### Posts-level特征 (46个)

#### 基本统计 (2个)

| 特征名称 | 描述 | 类型 |
|---------|------|------|
| `posts_count` | 收集到的帖子数量 | 数值 |
| `original_ratio` | 原创微博比例 | 数值 (0-1) |

#### 原创内容特征 (7个)

| 特征名称 | 描述 | 类型 |
|---------|------|------|
| `avg_text_length_original` | 平均文本长度 | 数值 |
| `avg_punctuation_count_original` | 平均标点符号数 | 数值 |
| `std_punctuation_count_original` | 标点符号数标准差 | 数值 |
| `avg_pic_count_original` | 平均图片数 | 数值 |
| `avg_video_count_original` | 平均视频数 | 数值 |
| `std_video_count_original` | 视频数标准差 | 数值 |
| `vocabulary_diversity_original` | 原创内容词汇多样性（unique词语/总词语） | 数值 (0-1) |

#### 原创互动特征 (6个)

| 特征名称 | 描述 | 类型 |
|---------|------|------|
| `avg_likes_original` | 原创微博平均点赞数 | 数值 |
| `std_likes_original` | 原创微博点赞数标准差 | 数值 |
| `avg_reposts_original` | 原创微博平均转发数 | 数值 |
| `std_reposts_original` | 原创微博转发数标准差 | 数值 |
| `avg_comments_original` | 原创微博平均评论数 | 数值 |
| `std_comments_original` | 原创微博评论数标准差 | 数值 |

#### 时间特征 (10个)

| 特征名称 | 描述 | 类型 |
|---------|------|------|
| `avg_post_interval` | 平均发帖间隔（秒） | 数值 |
| `std_post_interval` | 发帖间隔标准差（秒） | 数值 |
| `peak_hourly_posts` | 峰值小时发帖数 | 数值 |
| `peak_daily_posts` | 峰值日发帖数 | 数值 |
| `avg_daily_posts` | 平均每天发帖数量 | 数值 |
| `std_daily_posts` | 每天发帖数量标准差 | 数值 |
| `hour_distribution_mean` | 24小时分布均值 | 数值 (0-23) |
| `hour_distribution_std` | 24小时分布标准差 | 数值 |
| `hour_distribution_kurtosis` | 24小时分布峰度 | 数值 |
| `hour_distribution_skewness` | 24小时分布偏度 | 数值 |

#### 情感特征 (8个，基于SnowNLP，原创和转发分开计算)

| 特征名称 | 描述 | 类型 |
|---------|------|------|
| `avg_sentiment_positive_original` | 原创帖子积极情感平均值 | 数值 (0-1) |
| `std_sentiment_positive_original` | 原创帖子积极情感标准差 | 数值 |
| `avg_sentiment_negative_original` | 原创帖子消极情感平均值 | 数值 (0-1) |
| `std_sentiment_negative_original` | 原创帖子消极情感标准差 | 数值 |
| `avg_sentiment_positive_repost` | 转发评价积极情感平均值 | 数值 (0-1) |
| `std_sentiment_positive_repost` | 转发评价积极情感标准差 | 数值 |
| `avg_sentiment_negative_repost` | 转发评价消极情感平均值 | 数值 (0-1) |
| `std_sentiment_negative_repost` | 转发评价消极情感标准差 | 数值 |

#### 其他特征 (3个)

| 特征名称 | 描述 | 类型 |
|---------|------|------|
| `location_ratio` | 包含地理位置的微博比例 | 数值 (0-1) |
| `repost_user_entropy` | 转发用户信息熵 | 数值 |
| `vocabulary_diversity_repost` | 转发评价词汇多样性（unique词语/总词语） | 数值 (0-1) |


#### 语言特征（新增10个，jieba词性标注）

| 特征 | 描述 |
| --- | --- |
| `avg_pos_noun_count` | 每帖名词数量的均值 |
| `std_pos_noun_count` | 每帖名词数量的样本标准差 |
| `avg_pos_verb_count` | 每帖动词数量的均值 |
| `std_pos_verb_count` | 每帖动词数量的样本标准差 |
| `avg_pos_adjective_count` | 每帖形容词数量的均值 |
| `std_pos_adjective_count` | 每帖形容词数量的样本标准差 |
| `avg_pos_adverb_count` | 每帖副词数量的均值 |
| `std_pos_adverb_count` | 每帖副词数量的样本标准差 |
| `avg_pos_pronoun_count` | 每帖代词数量的均值 |
| `std_pos_pronoun_count` | 每帖代词数量的样本标准差 |

词性子类按标签首字母n/v/a/d/r归类。只统计本人正文和转发评论；跨帖标准差使用ddof=1。

## 模型评估

从实际训练数据中按账号划分8,643个训练账号和2,161个测试账号；在训练部分做五折交叉验证和参数搜索。

| 指标 | 0.4.0 |
| --- | ---: |
| 测试Accuracy | 97.08% |
| 测试Macro-F1 | 0.9708 |
| 机器人Precision | 0.9779 |
| 机器人Recall | 0.9623 |
| 机器人F1 | 0.9700 |
| 调参内CV机器人F1 | 0.9728 ± 0.0081 |

这些指标使用独立留出模型计算；随包提供的默认模型随后使用全部10,804个账号重新拟合。新增语言特征与原46维特征的同数据对照在本次测试中Macro-F1持平。完整实验配置见[模型说明](https://github.com/mengxiao2000/pybotfinder/blob/main/MODEL_CARD.md)。

## 采集、提取与重新训练

```bash
pybotfinder-collect --user-id USER_ID --cookie "YOUR_WEIBO_COOKIE"
pybotfinder-extract --user-id USER_ID --profiles-dir dataset/profiles_dir --posts-dir dataset/posts_dir
python retrain_model.py --dataset dataset --account-lists account_list --output-dir artifacts
```

重新训练需要对应的原始资料与微博JSON。仓库与安装包提供模型、UID列表和代码，不分发采集Cookie或账号原始内容。

## 许可证

[MIT](https://github.com/mengxiao2000/pybotfinder/blob/main/LICENSE)。
