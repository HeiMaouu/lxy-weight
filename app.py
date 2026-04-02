"""
柳小雨体重记录 - Flask Web 应用
可爱的粉色系体重记录应用，带 AI 分析功能
"""

import os
import json
import base64
from datetime import datetime
from flask import Flask, render_template, request, jsonify
import pandas as pd
from openai import OpenAI

app = Flask(__name__)

# 数据文件路径
DATA_FILE = 'weight.xlsx'
FOOD_FILE = 'food.xlsx'
HELLO_KITTY = 'HelloKitty.png'
NODE_ICON = '结点.png'

# OpenAI 客户端配置
# 主客户端用于文本分析（qwen3.5-plus）
client = OpenAI(
    api_key="sk-840ecbb5729945a79f1e3aeed0260a03",
    base_url="https://dashscope.aliyuncs.com/api/v2/apps/protocols/compatible-mode/v1",
)

# 视觉模型客户端（使用阿里云 DashScope 原生 API）
vision_client = OpenAI(
    api_key="sk-840ecbb5729945a79f1e3aeed0260a03",
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)


def load_data():
    """读取 Excel 数据"""
    df = pd.read_excel(DATA_FILE, engine='openpyxl')
    # 获取列名
    cols = df.columns.tolist()
    # 重命名列为英文
    df.columns = ['date', 'weight']
    # 将 Excel 日期序号转换为实际日期
    df['date'] = pd.to_datetime(df['date'], unit='D', origin='1899-12-30')
    df['date_str'] = df['date'].dt.strftime('%Y-%m-%d')
    df['weight'] = df['weight'].round(1)
    return df


def save_data(df):
    """保存数据到 Excel"""
    # 转换回 Excel 日期序号
    df_copy = df.copy()
    df_copy['date_num'] = (pd.to_datetime(df_copy['date']) - pd.Timestamp('1899-12-30')).dt.days
    output_df = pd.DataFrame({
        df.columns[0]: df_copy['date_num'],
        df.columns[1]: df_copy['weight']
    })
    output_df.to_excel(DATA_FILE, index=False, engine='openpyxl')


def load_food_data():
    """读取食物记录数据"""
    try:
        df = pd.read_excel(FOOD_FILE, engine='openpyxl')
        if len(df) == 0:
            return pd.DataFrame(columns=['date', 'food_name', 'calories', 'date_str'])
        df.columns = ['date', 'food_name', 'calories']
        df['date'] = pd.to_datetime(df['date'], unit='D', origin='1899-12-30')
        df['date_str'] = df['date'].dt.strftime('%Y-%m-%d')
        df['calories'] = df['calories'].round(0).astype(int)
        return df
    except FileNotFoundError:
        # 如果文件不存在，返回空 DataFrame
        return pd.DataFrame(columns=['date', 'food_name', 'calories', 'date_str'])
    except Exception as e:
        print(f"加载食物数据失败：{e}")
        return pd.DataFrame(columns=['date', 'food_name', 'calories', 'date_str'])


def save_food_data(df):
    """保存食物记录到 Excel"""
    if len(df) == 0:
        # 创建空文件
        pd.DataFrame(columns=['date', 'food_name', 'calories']).to_excel(FOOD_FILE, index=False, engine='openpyxl')
        return

    df_copy = df.copy()
    # 只保存必要的列，转换为 Excel 日期序号
    df_copy['date_num'] = (pd.to_datetime(df_copy['date']) - pd.Timestamp('1899-12-30')).dt.days
    output_df = pd.DataFrame({
        'date': df_copy['date_num'],
        'food_name': df_copy['food_name'],
        'calories': df_copy['calories'].astype(int)
    })
    output_df.to_excel(FOOD_FILE, index=False, engine='openpyxl')


@app.route('/')
def index():
    """首页"""
    return render_template('index.html')


@app.route('/api/data', methods=['GET'])
def get_data():
    """获取所有数据"""
    df = load_data()
    data = []
    for _, row in df.iterrows():
        data.append({
            'date': row['date_str'],
            'weight': float(row['weight'])
        })
    return jsonify({'success': True, 'data': data})


@app.route('/api/add', methods=['POST'])
def add_record():
    """添加记录"""
    try:
        data = request.json
        new_date = data.get('date')
        new_weight = float(data.get('weight'))

        df = load_data()

        # 检查日期是否已存在
        if new_date in df['date_str'].values:
            return jsonify({'success': False, 'message': '该日期已存在，请使用修改功能'})

        # 添加新记录
        new_row = pd.DataFrame({
            'date': [pd.to_datetime(new_date)],
            'weight': [new_weight],
            'date_str': [new_date]
        })
        df = pd.concat([df, new_row], ignore_index=True)

        # 按日期排序
        df = df.sort_values('date')

        save_data(df)
        return jsonify({'success': True, 'message': '添加成功!'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/update', methods=['POST'])
def update_record():
    """修改记录"""
    try:
        data = request.json
        target_date = data.get('date')
        new_weight = float(data.get('weight'))

        df = load_data()

        # 查找并更新
        mask = df['date_str'] == target_date
        if not mask.any():
            return jsonify({'success': False, 'message': '该日期不存在'})

        df.loc[mask, 'weight'] = new_weight
        save_data(df)
        return jsonify({'success': True, 'message': '修改成功!'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/delete', methods=['POST'])
def delete_record():
    """删除记录"""
    try:
        data = request.json
        target_date = data.get('date')

        df = load_data()

        # 查找并删除
        mask = df['date_str'] == target_date
        if not mask.any():
            return jsonify({'success': False, 'message': '该日期不存在'})

        df = df[~mask]
        save_data(df)
        return jsonify({'success': True, 'message': '删除成功!'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/analyze', methods=['POST'])
def analyze():
    """AI 分析近五天体重变化"""
    try:
        df = load_data()

        # 获取近五天数据
        recent_df = df.tail(5)
        data_text = "\n".join([f"{row['date_str']}: {row['weight']}斤" for _, row in recent_df.iterrows()])

        # 计算趋势
        if len(recent_df) >= 2:
            change = recent_df.iloc[-1]['weight'] - recent_df.iloc[0]['weight']
            trend = "下降" if change < 0 else ("上升" if change > 0 else "持平")
            change_abs = abs(change)
        else:
            trend = "数据不足"
            change_abs = 0

        prompt = f"""请分析以下体重数据的变化趋势，并给出健康建议。

数据（近 5 天）:
{data_text}

整体趋势：{trend}，变化{change_abs:.1f}斤

请用可爱、鼓励的语气回复，字数在 100 字以内，多用 emoji 表情 🎀✨💪"""

        response = client.responses.create(
            model="qwen3.5-plus",
            input=prompt
        )

        analysis = response.output_text

        return jsonify({'success': True, 'analysis': analysis})
    except Exception as e:
        return jsonify({'success': False, 'message': f'分析失败：{str(e)}'})


@app.route('/api/food_analyze', methods=['POST'])
def food_analyze():
    """AI 分析食物摄入热量"""
    try:
        data = request.json
        food_text = data.get('food_text', '')

        if not food_text:
            return jsonify({'success': False, 'message': '请输入食物内容'})

        prompt = f"""请扮演一位专业的营养师。根据用户输入的食物清单，完成以下任务：
1. 估算总热量：根据常见食物分量，估算这顿饭/这一天的总热量（大卡）
2. 健康建议：根据用户的饮食结构，给出 2-3 条具体的、可爱的、鼓励性质的饮食改进建议

用户输入的食物：
{food_text}

请严格按照以下 JSON 格式返回数据（不要有其他内容）：
{{
    "calories": 数字（总热量，大卡）,
    "advice": "字符串（健康建议，2-3 条，用可爱的语气，可以带 emoji）"
}}"""

        response = client.responses.create(
            model="qwen3.5-plus",
            input=prompt
        )

        # 解析返回的 JSON
        import re
        response_text = response.output_text
        # 提取 JSON 部分（处理可能的 markdown 包裹）
        json_match = re.search(r'\{[\s\S]*\}', response_text)
        if json_match:
            response_text = json_match.group()

        result = json.loads(response_text)

        return jsonify({
            'success': True,
            'calories': result.get('calories', 0),
            'advice': result.get('advice', '')
        })
    except json.JSONDecodeError as e:
        return jsonify({'success': False, 'message': f'AI 返回格式错误：{str(e)}'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'分析失败：{str(e)}'})


@app.route('/api/food_records', methods=['GET'])
def get_food_records():
    """获取食物记录"""
    try:
        df = load_food_data()
        data = []
        for _, row in df.iterrows():
            data.append({
                'id': int(row.name),
                'date': row['date_str'],
                'food_name': row['food_name'],
                'calories': int(row['calories'])
            })
        return jsonify({'success': True, 'data': data})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/food_record', methods=['POST'])
def add_food_record():
    """添加食物记录"""
    try:
        data = request.json
        date = data.get('date')
        food_name = data.get('food_name')
        calories = float(data.get('calories'))

        if not date or not food_name:
            return jsonify({'success': False, 'message': '请填写完整信息'})

        df = load_food_data()

        # 添加新记录
        new_row = pd.DataFrame({
            'date': [pd.to_datetime(date)],
            'food_name': [food_name],
            'calories': [calories],
            'date_str': [date]
        })
        df = pd.concat([df, new_row], ignore_index=True)

        save_food_data(df)
        return jsonify({'success': True, 'message': '添加成功!'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/food_record/<int:record_id>', methods=['DELETE'])
def delete_food_record(record_id):
    """删除食物记录"""
    try:
        df = load_food_data()

        if len(df) == 0:
            return jsonify({'success': False, 'message': '没有可删除的记录'})

        # 使用位置删除，而不是 label
        df = df.drop(df.index[record_id]).reset_index(drop=True)
        save_food_data(df)
        return jsonify({'success': True, 'message': '删除成功!'})
    except IndexError:
        return jsonify({'success': False, 'message': '记录不存在'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/analyze_diet', methods=['POST'])
def analyze_diet():
    """AI 分析食物图片（支持视觉识别）"""
    try:
        # 检查是否有图片文件
        if 'image' not in request.files:
            return jsonify({'success': False, 'message': '请上传图片文件'})

        image_file = request.files['image']
        food_text = request.form.get('food_text', '')

        # 验证文件格式
        allowed_extensions = {'png', 'jpg', 'jpeg', 'webp'}
        filename = image_file.filename.lower()
        ext = filename.rsplit('.', 1)[1] if '.' in filename else ''

        if ext not in allowed_extensions:
            return jsonify({'success': False, 'message': '不支持的图片格式，请上传 PNG、JPG 或 WEBP 格式'})

        # 验证文件大小（最大 10MB）
        image_file.seek(0, 2)  # 移动到文件末尾
        file_size = image_file.tell()
        image_file.seek(0)  # 重置到文件开头

        if file_size > 10 * 1024 * 1024:
            return jsonify({'success': False, 'message': '图片大小不能超过 10MB'})

        # 转换为 Base64
        image_base64 = base64.b64encode(image_file.read()).decode('utf-8')

        # 构建 Prompt
        prompt_text = "请识别图中的食物，估算总重量和总热量（大卡）。"
        if food_text:
            prompt_text += f"\n\n用户补充说明：{food_text}"
        prompt_text += "\n\n如果图中有多道菜，请分别列出。最后给出一句可爱的饮食建议。"

        # 调用支持视觉的 AI 模型
        # 使用阿里云 DashScope 原生 API 支持视觉模型
        try:
            messages = [
                {
                    "role": "system",
                    "content": "你是一位专业的营养师，擅长通过照片识别食物并估算热量。请用可爱、专业的语气回复。"
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/{ext};base64,{image_base64}"
                            }
                        },
                        {
                            "type": "text",
                            "text": prompt_text
                        }
                    ]
                }
            ]

            # 使用 qwen2.5-vl 视觉模型（DashScope 原生 API）
            response = vision_client.chat.completions.create(
                model="qwen2.5-vl-72b-instruct",
                messages=messages,
                max_tokens=1000
            )

            ai_response = response.choices[0].message.content

        except Exception as e:
            # 返回详细错误信息帮助调试
            return jsonify({
                'success': False,
                'message': f'视觉识别不可用：{str(e)}。请检查 API Key 是否支持视觉模型，或尝试仅使用文字输入。'
            })

        # 解析 AI 返回的内容，提取热量和建议
        # 尝试从 AI 回复中提取数字热量值
        import re
        # 匹配热量数字（如"约 500 大卡"、"总热量：350kcal"）
        calorie_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:大卡|kcal|卡路里|热量)', ai_response, re.IGNORECASE)

        calories = 0
        if calorie_match:
            calories = int(float(calorie_match.group(1)))

        # 如果没有找到数字，尝试用 AI 再次提取结构化数据
        if calories == 0:
            extract_prompt = f"""从以下文本中提取热量数值（数字）和健康建议：
"{ai_response}"

请返回 JSON 格式：{{"calories": 数字，"advice": "建议文本", "details": "食物详情"}}"""

            extract_response = client.responses.create(
                model="qwen3.5-plus",
                input=extract_prompt
            )

            extract_text = extract_response.output_text
            json_match = re.search(r'\{[\s\S]*\}', extract_text)
            if json_match:
                extract_data = json.loads(json_match.group())
                calories = extract_data.get('calories', 0)
                advice = extract_data.get('advice', ai_response)
                details = extract_data.get('details', '')
            else:
                return jsonify({
                    'success': False,
                    'message': '无法解析 AI 返回结果，请重试'
                })
        else:
            # 有热量数值，直接返回
            advice_match = re.search(r'(?:建议 | 小贴士 | 提醒)[:：\s]*(.+?)(?:\n|$)', ai_response, re.DOTALL)
            advice = advice_match.group(1).strip() if advice_match else ai_response
            details = ai_response[:200]

        return jsonify({
            'success': True,
            'calories': calories,
            'advice': advice,
            'details': details
        })

    except Exception as e:
        return jsonify({'success': False, 'message': f'分析失败：{str(e)}'})


if __name__ == '__main__':
    # 创建 templates 和 static 文件夹（如果不存在）
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)
    print("🌸 柳小雨体重记录应用启动中...")
    print("📊 数据文件：weight.xlsx")
    print("🌐 访问地址：http://127.0.0.1:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
