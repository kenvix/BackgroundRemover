# 生产环境部署指南

## 🚀 生产环境 vs 开发环境

### 开发环境（Flask开发服务器）
- ✅ 快速启动，适合开发和测试
- ❌ 单线程，性能有限
- ❌ 不适合生产环境
- ⚠️ 会显示警告: "This is a development server. Do not use it in a production deployment."

### 生产环境（Gunicorn WSGI服务器）
- ✅ 多进程支持，高性能
- ✅ 稳定可靠，适合生产环境
- ✅ 支持负载均衡
- ✅ 更好的并发处理能力

## 📋 生产环境部署步骤

### 1. 安装生产环境依赖
```bash
pip install -r requirements.txt
# 确保包含: gunicorn, gevent
```

### 2. 使用生产环境启动

#### 方式A: 直接启动生产服务器
```bash
./start-production.sh
```

#### 方式B: SystemD服务（推荐）
```bash
# 安装生产环境服务
./systemd-service.sh install --production

# 查看服务状态
./systemd-service.sh status

# 查看服务日志
./systemd-service.sh logs
```

#### 方式C: 手动使用Gunicorn
```bash
gunicorn -c gunicorn_config.py server:app
```

### 3. 服务管理命令

```bash
# 切换到生产环境
./systemd-service.sh switch --production

# 切换到开发环境
./systemd-service.sh switch --dev

# 重启服务
./systemd-service.sh restart

# 查看状态
./systemd-service.sh status
```

## ⚙️ 生产环境配置

### 环境变量
```bash
export HOST=0.0.0.0          # 服务器地址
export PORT=30006            # 服务端口
export WORKERS=4             # 工作进程数
export DEBUG=False           # 关闭调试模式
export TRANSFORMERS_OFFLINE=1  # 启用离线模式（可选）
```

### Gunicorn配置调优
编辑 `gunicorn_config.py` 文件：

```python
# 根据服务器配置调整
workers = 4                    # CPU核心数 x 2
worker_connections = 1000      # 每个worker的连接数
timeout = 300                  # 超时时间（秒）
max_requests = 1000           # 每个worker最大请求数
max_requests_jitter = 100     # 请求数抖动
```

## 🔒 安全考虑

### 1. 反向代理（推荐）
使用Nginx作为反向代理：

```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    client_max_body_size 16M;
    
    location / {
        proxy_pass http://127.0.0.1:30006;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300s;
        proxy_connect_timeout 75s;
    }
}
```

### 2. HTTPS配置
```bash
# 使用Let's Encrypt
sudo certbot --nginx -d your-domain.com
```

### 3. 防火墙设置
```bash
# 只允许必要端口
sudo ufw allow 22    # SSH
sudo ufw allow 80    # HTTP
sudo ufw allow 443   # HTTPS
sudo ufw enable
```

## 📊 性能监控

### 1. 系统资源监控
```bash
# 查看CPU和内存使用
htop

# 查看GPU使用（如果使用CUDA）
nvidia-smi

# 查看服务日志
./systemd-service.sh logs
```

### 2. 服务健康检查
```bash
# API健康检查
curl http://localhost:30006/health

# 性能测试
ab -n 100 -c 10 -T 'multipart/form-data' http://localhost:30006/info
```

## 🐳 Docker生产环境部署

### 1. 构建生产镜像
```bash
docker build -t background-remover:production .
```

### 2. 运行生产容器
```bash
docker run -d \
  --name background-remover \
  -p 30006:30006 \
  -e WORKERS=4 \
  -e DEBUG=False \
  --restart unless-stopped \
  background-remover:production
```

### 3. Docker Compose生产配置
```yaml
version: '3.8'
services:
  background-remover:
    build: .
    ports:
      - "30006:30006"
    environment:
      - HOST=0.0.0.0
      - PORT=30006
      - DEBUG=false
      - WORKERS=4
    restart: unless-stopped
    deploy:
      resources:
        limits:
          memory: 8G
        reservations:
          memory: 4G
```

## 🚨 故障排除

### 常见问题

1. **服务启动失败**
   ```bash
   # 查看详细错误日志
   ./systemd-service.sh logs
   
   # 检查端口是否被占用
   sudo netstat -tlnp | grep 30006
   ```

2. **内存不足**
   ```bash
   # 调整systemd服务的内存限制
   # 编辑: ~/.config/systemd/user/background-remover-production.service
   MemoryMax=16G
   
   # 重新加载配置
   ./systemd-service.sh reload
   ```

3. **模型加载失败**
   ```bash
   # 检查模型缓存
   ls -la ~/.cache/huggingface/
   
   # 清除缓存重新下载
   rm -rf ~/.cache/huggingface/transformers/
   ```

4. **权限问题**
   ```bash
   # 检查文件权限
   ls -la /home/kenvix/Work-Station/BackgroundRemover/
   
   # 修复权限
   chmod +x *.sh
   ```

## 📈 性能优化建议

1. **硬件要求**
   - 推荐: 8GB+ RAM
   - 推荐: 4+ CPU核心
   - 推荐: NVIDIA GPU（CUDA支持）

2. **系统优化**
   ```bash
   # 增加文件描述符限制
   echo "* soft nofile 65536" >> /etc/security/limits.conf
   echo "* hard nofile 65536" >> /etc/security/limits.conf
   
   # 优化网络参数
   echo "net.core.somaxconn = 1024" >> /etc/sysctl.conf
   sysctl -p
   ```

3. **应用优化**
   - 启用模型预加载
   - 使用模型量化（如需要）
   - 配置适当的worker数量
   - 启用模型缓存