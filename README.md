# Background Remover HTTP API Server

这是一个基于RMBG-2.0模型的背景移除HTTP服务器，提供高性能的RESTful API接口。

## 功能特性

- ✅ **FastAPI框架** - 现代、高性能的Python Web框架
- ✅ **自动API文档** - 内置Swagger UI和ReDoc文档
- ✅ **异步处理** - 原生支持异步操作，更高的并发性能
- ✅ **类型安全** - 完整的类型提示和自动验证
- ✅ RESTful API设计，符合HTTP标准
- ✅ 支持多种图片格式（JPEG, PNG, GIF, BMP, TIFF, WEBP）
- ✅ 通过HTTP form直接接受二进制图片数据
- ✅ 成功时直接返回图片数据，失败时返回JSON错误信息
- ✅ 模型和服务器解耦合设计，便于更换模型
- ✅ 支持Huggingface离线模式
- ✅ 完善的错误处理和日志记录
- ✅ 健康检查接口

## 安装依赖

```bash
pip install -r requirements.txt
```

## 环境变量配置

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `MODEL_TYPE` | `rmbg` | 模型类型 |
| `MODEL_NAME` | `briaai/RMBG-2.0` | 模型名称 |
| `DEVICE` | `auto` | 设备选择（cuda/cpu/auto） |
| `HOST` | `0.0.0.0` | 服务器监听地址 |
| `PORT` | `5000` | 服务器端口 |
| `DEBUG` | `False` | 调试模式 |
| `TRANSFORMERS_OFFLINE` | `0` | Huggingface离线模式（1启用） |

## 启动服务器

### 方式1: 直接启动
```bash
./start.sh
```

### 方式2: Python直接启动
```bash
python server.py
```

### 方式3: SystemD服务（推荐用于生产环境）
```bash
# 安装并启动服务（开机自启）
./systemd-service.sh install

# 其他服务管理命令
./systemd-service.sh start      # 启动服务
./systemd-service.sh stop       # 停止服务
./systemd-service.sh restart    # 重启服务
./systemd-service.sh status     # 查看状态
./systemd-service.sh logs       # 查看日志
./systemd-service.sh enable     # 启用开机自启
./systemd-service.sh disable    # 禁用开机自启
./systemd-service.sh uninstall  # 卸载服务
```

### 方式4: Docker启动
```bash
docker-compose up --build
```

## API接口

### 1. 背景移除接口

**请求**
```
POST /remove-background
Content-Type: multipart/form-data

参数：
- image: 图片文件（二进制数据）
```

**成功响应**
```
HTTP/1.1 200 OK
Content-Type: image/png

[PNG图片二进制数据，带透明背景]
```

**错误响应**
```json
{
    "error": "错误类型",
    "message": "详细错误信息"
}
```

### 2. 健康检查

**请求**
```
GET /health
```

**响应**
```json
{
    "status": "healthy",
    "message": "Background remover service is running"
}
```

### 3. 服务信息

**请求**
```
GET /info
```

**响应**
```json
{
    "service": "Background Remover API",
    "version": "1.0.0",
    "model_type": "rmbg",
    "model_name": "briaai/RMBG-2.0",
    "supported_formats": ["image/jpeg", "image/png", ...],
    "max_file_size": "16MB",
    "model_ready": true
}
```

## 使用示例

### cURL
```bash
# 上传图片并获取去背景结果
curl -X POST -F "image=@your_image.jpg" \
  http://localhost:5000/remove-background \
  --output result.png

# 健康检查
curl http://localhost:5000/health
```

### Python
```python
import requests

# 上传图片
with open('your_image.jpg', 'rb') as f:
    files = {'image': f}
    response = requests.post('http://localhost:5000/remove-background', files=files)

if response.status_code == 200:
    # 保存结果图片
    with open('result.png', 'wb') as f:
        f.write(response.content)
    print("背景移除成功！")
else:
    print("错误：", response.json())
```

### JavaScript (浏览器)
```javascript
const formData = new FormData();
formData.append('image', fileInput.files[0]);

fetch('/remove-background', {
    method: 'POST',
    body: formData
})
.then(response => {
    if (response.ok) {
        return response.blob();
    }
    throw new Error('请求失败');
})
.then(blob => {
    const url = URL.createObjectURL(blob);
    const img = document.createElement('img');
    img.src = url;
    document.body.appendChild(img);
})
.catch(error => console.error('错误：', error));
```

## 错误代码

| 状态码 | 说明 |
|--------|------|
| 200 | 成功 |
| 400 | 请求错误（如：无效文件格式） |
| 404 | 接口不存在 |
| 405 | 方法不允许 |
| 413 | 文件过大 |
| 500 | 服务器内部错误 |
| 503 | 模型未就绪 |

## 架构说明

### 模块解耦合设计

1. **模型层** (`model.py`): 
   - 抽象基类 `BaseBackgroundRemover`
   - RMBG模型实现 `RMBGModel`
   - 模型工厂 `ModelFactory`

2. **服务层** (`server.py`):
   - Flask Web服务器
   - RESTful API路由
   - 错误处理和日志

3. **配置层**:
   - 环境变量配置
   - 离线模式支持

### 扩展性

要添加新的背景移除模型，只需：

1. 继承 `BaseBackgroundRemover` 类
2. 实现 `remove_background()` 和 `is_ready()` 方法
3. 在 `ModelFactory` 中注册新模型类型

## 注意事项

1. 首次运行时会自动下载模型（约2GB），请确保网络连接正常
2. GPU加速需要安装CUDA环境，否则会自动切换到CPU模式
3. 建议使用PNG格式保存结果，以保持透明背景
4. 单个文件大小限制为16MB