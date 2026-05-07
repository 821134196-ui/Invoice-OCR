# 发票识别系统 (Invoice Recognition System)

一个完整的发票识别 Web 工具，支持增值税专用发票、增值税普通发票、电子发票的自动识别与结构化提取。

## 功能特性

### 核心功能
- **多格式支持**：支持 JPG、PNG、PDF 格式发票上传
- **批量上传**：支持拖拽批量上传，实时显示上传进度
- **自动识别**：自动提取发票关键字段（发票代码、号码、日期、购销方信息、金额、税额等）
- **商品明细**：完整解析发票商品明细行
- **人工校对**：识别结果支持人工二次校对修改
- **按字段重识别**：支持单个字段重新识别
- **发票去重**：基于发票代码+号码组合自动判重

### 数据管理
- **批量导出**：支持 Excel、CSV、JSON 三种格式导出
- **历史记录**：支持按日期范围、销售方、金额区间筛选查询
- **分页浏览**：识别历史分页展示，支持多选操作

### 统计分析
- **识别量统计**：每日识别量趋势图
- **准确率统计**：各字段识别准确率看板
- **耗时统计**：平均识别耗时分析

## 技术栈

### 后端
- **框架**：Python FastAPI
- **异步任务**：Celery + Redis
- **OCR引擎**：MockOCR (可替换为 PaddleOCR/EasyOCR)
- **数据库**：PostgreSQL
- **缓存/队列**：Redis
- **文件存储**：MinIO

### 前端
- **框架**：React 18
- **UI组件库**：Ant Design 5
- **状态管理**：Zustand
- **数据请求**：Axios + React Query
- **图表**：Recharts
- **构建工具**：Vite

### 基础设施
- **容器化**：Docker + Docker Compose
- **反向代理**：Nginx

## 项目结构

```
kt-6-1/
├── backend/                          # 后端服务
│   ├── app/
│   │   ├── api/                      # API 路由
│   │   │   ├── invoices.py           # 发票管理接口
│   │   │   ├── upload.py             # 上传识别接口
│   │   │   ├── export.py             # 数据导出接口
│   │   │   └── statistics.py         # 统计报表接口
│   │   ├── core/                      # 核心配置
│   │   │   ├── config.py             # 配置管理
│   │   │   └── database.py           # 数据库连接
│   │   ├── models/                    # 数据库模型
│   │   │   └── invoice.py            # 发票相关模型
│   │   ├── schemas/                   # Pydantic 模型
│   │   │   └── invoice.py            # 发票相关 Schema
│   │   ├── services/                  # 业务服务层
│   │   │   ├── invoice_service.py    # 发票业务逻辑
│   │   │   └── file_storage.py       # 文件存储服务 (MinIO)
│   │   ├── tasks/                     # Celery 任务
│   │   │   ├── celery_app.py         # Celery 应用配置
│   │   │   └── ocr_tasks.py          # OCR 识别任务
│   │   ├── utils/                     # 工具模块
│   │   │   ├── regex_parser.py       # 发票字段正则解析
│   │   │   └── amount_validator.py   # 金额校验/税率推算
│   │   └── main.py                    # FastAPI 应用入口
│   ├── tests/                         # 单元测试
│   │   ├── test_regex_parser.py
│   │   └── test_amount_validator.py
│   ├── requirements.txt               # Python 依赖
│   ├── Dockerfile                     # 后端镜像
│   └── Dockerfile.worker              # OCR Worker 镜像
│
├── frontend/                          # 前端应用
│   ├── src/
│   │   ├── api/                       # API 调用
│   │   │   └── index.ts
│   │   ├── pages/                     # 页面组件
│   │   │   ├── UploadPage.tsx        # 上传识别页面
│   │   │   ├── HistoryPage.tsx       # 历史记录页面
│   │   │   └── StatisticsPage.tsx    # 统计看板页面
│   │   ├── store/                     # 状态管理
│   │   │   └── index.ts
│   │   ├── types/                     # TypeScript 类型
│   │   │   └── index.ts
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   └── index.css
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── Dockerfile                     # 前端镜像
│   └── nginx.conf                     # Nginx 配置
│
├── docker-compose.yml                 # Docker 编排
├── .env.example                       # 环境变量示例
└── README.md
```

## 快速开始

### 环境要求
- Docker 20.10+
- Docker Compose 2.0+

### 启动步骤

1. **克隆项目并进入目录**
```bash
cd kt-6-1
```

2. **配置环境变量**
```bash
cp .env.example .env
# 编辑 .env 文件，根据需要修改配置
```

3. **一键启动所有服务**
```bash
docker-compose up -d
```

4. **等待服务启动完成**
首次启动需要构建镜像，可能需要 5-10 分钟。

5. **访问应用**
- 前端界面: http://localhost
- API 文档: http://localhost:8000/docs
- MinIO 控制台: http://localhost:9001 (用户名: minioadmin, 密码: minioadmin)

### 停止服务
```bash
docker-compose down
```

### 查看日志
```bash
# 查看所有服务日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f backend
docker-compose logs -f ocr-worker
```

## API 文档

### 基础信息
- 基础路径: `/api/v1`
- 文档地址: `http://localhost:8000/docs` (Swagger UI)
- 文档地址: `http://localhost:8000/redoc` (ReDoc)

### 主要接口

#### 1. 文件上传
```
POST /api/v1/upload/
Content-Type: multipart/form-data

参数:
- files: File[] (支持 JPG/PNG/PDF)

返回:
{
  "task_ids": ["uuid1", "uuid2"],
  "total_files": 2
}
```

#### 2. 查询识别任务状态
```
GET /api/v1/upload/task/{task_id}

返回:
{
  "task_id": "uuid",
  "status": "PENDING|PROCESSING|SUCCESS|FAILED",
  "file_name": "invoice.jpg",
  "created_at": "2024-01-15T10:00:00"
}
```

#### 3. 获取识别结果
```
GET /api/v1/upload/result/{task_id}

返回:
{
  "task_id": "uuid",
  "status": "SUCCESS",
  "invoice": {
    "id": "uuid",
    "invoice_code": "044002100111",
    "invoice_number": "87654321",
    "invoice_date": "2024-01-15T00:00:00",
    "buyer_name": "北京科技有限公司",
    "buyer_tax_number": "91110108MA0123456P",
    "seller_name": "上海贸易有限公司",
    "seller_tax_number": "91310115MA1G67890A",
    "amount": 10000.00,
    "tax_amount": 1300.00,
    "total_amount": 11300.00,
    "tax_rate": 13.00,
    "items": [...]
  },
  "recognition_time_ms": 2500
}
```

#### 4. 发票列表查询
```
GET /api/v1/invoices/

参数:
- page: 页码 (默认 1)
- page_size: 每页数量 (默认 20, 最大 100)
- start_date: 开始日期 (YYYY-MM-DD)
- end_date: 结束日期 (YYYY-MM-DD)
- seller_tax_number: 销售方税号
- min_amount: 最小金额
- max_amount: 最大金额
- is_duplicate: 是否重复 (true/false)

返回:
{
  "total": 100,
  "page": 1,
  "page_size": 20,
  "items": [...]
}
```

#### 5. 更新发票信息
```
PUT /api/v1/invoices/{invoice_id}

参数:
{
  "invoice_code": "044002100111",
  "invoice_number": "87654321",
  "is_verified": true
}
```

#### 6. 导出数据
```
POST /api/v1/export/

参数:
{
  "invoice_ids": ["uuid1", "uuid2"],
  "format": "excel|csv|json"
}

返回: 文件流
```

#### 7. 统计查询
```
GET /api/v1/statistics/overview
GET /api/v1/statistics/daily
```

## 字段映射说明

### 发票主表字段

| 字段名 | 说明 | 示例值 |
|--------|------|--------|
| invoice_code | 发票代码 | 044002100111 |
| invoice_number | 发票号码 | 87654321 |
| invoice_date | 开票日期 | 2024-01-15 |
| buyer_name | 购买方名称 | 北京科技有限公司 |
| buyer_tax_number | 购买方税号 | 91110108MA0123456P |
| buyer_address_phone | 购买方地址电话 | 北京市海淀区... |
| buyer_bank_account | 购买方开户行及账号 | 中国工商银行... |
| seller_name | 销售方名称 | 上海贸易有限公司 |
| seller_tax_number | 销售方税号 | 91310115MA1G67890A |
| seller_address_phone | 销售方地址电话 | 上海市浦东新区... |
| seller_bank_account | 销售方开户行及账号 | 中国建设银行... |
| amount | 不含税金额 | 10000.00 |
| tax_amount | 税额 | 1300.00 |
| total_amount | 价税合计 | 11300.00 |
| tax_rate | 税率(%) | 13.00 |
| invoice_type | 发票类型 | 增值税专用发票 |
| invoice_category | 发票种类 | 增值税专用发票 |
| remark | 备注 | 办公用品采购 |
| is_duplicate | 是否重复 | false |
| is_verified | 是否已校验 | false |
| recognition_accuracy | 识别准确率(%) | 95.50 |
| recognition_time_ms | 识别耗时(ms) | 2500 |

### 商品明细字段

| 字段名 | 说明 | 示例值 |
|--------|------|--------|
| line_number | 行号 | 1 |
| item_name | 商品名称 | 笔记本电脑 |
| specification | 规格型号 | 14英寸 i5 16G |
| unit | 单位 | 台 |
| quantity | 数量 | 2.0000 |
| unit_price | 单价 | 5000.000000 |
| amount | 金额 | 10000.00 |
| tax_rate | 税率(%) | 13.00 |
| tax_amount | 税额 | 1300.00 |

## 单元测试

### 运行测试
```bash
# 进入后端容器
docker-compose exec backend bash

# 运行测试
pytest tests/ -v

# 运行测试并生成覆盖率报告
pytest tests/ -v --cov=app --cov-report=html
```

### 测试模块

#### 1. 正则解析测试 (`tests/test_regex_parser.py`)
- 测试发票代码/号码提取
- 测试日期格式解析
- 测试金额/税额提取
- 测试商品明细解析

#### 2. 金额校验测试 (`tests/test_amount_validator.py`)
- 测试金额关系验证
- 测试税率推算
- 测试从价税合计反推金额
- 测试识别准确率计算

## 架构说明

### 整体架构
```
                    ┌─────────────┐
                    │   Frontend  │
                    │   (React)   │
                    └──────┬──────┘
                           │
                           ▼
                    ┌─────────────┐
                    │   Nginx     │
                    │ (Reverse    │
                    │   Proxy)    │
                    └──────┬──────┘
                           │
           ┌───────────────┼───────────────┐
           │               │               │
           ▼               ▼               ▼
    ┌──────────┐    ┌──────────┐    ┌──────────┐
    │  Backend │    │  MinIO   │    │  Redis   │
    │ (FastAPI)│    │ (文件存储)│    │ (缓存队列)│
    └────┬─────┘    └──────────┘    └────┬─────┘
         │                                  │
         │            ┌──────────┐         │
         │            │ PostgreSQL│        │
         └───────────►│ (数据库)  │◄───────┘
                      └──────────┘
                           ▲
                           │
                    ┌──────┴──────┐
                    │  OCR Worker │
                    │  (Celery)   │
                    └─────────────┘
```

### 数据流程
1. **上传阶段**: 用户上传发票文件 → 前端 → Nginx → Backend → MinIO
2. **任务提交**: Backend 提交 OCR 任务到 Redis 队列
3. **处理阶段**: OCR Worker 从队列获取任务 → 从 MinIO 下载文件 → OCR 识别 → 正则解析 → 金额校验
4. **存储阶段**: 识别结果保存到 PostgreSQL
5. **查询阶段**: 前端查询结果 → Backend → PostgreSQL/Redis

## 自定义配置

### 替换 OCR 引擎

当前使用 MockOCR 用于演示，可替换为真实 OCR 引擎：

1. **PaddleOCR (推荐)**
```python
# 修改 backend/app/tasks/ocr_tasks.py
from paddleocr import PaddleOCR

class PaddleOCRService:
    def __init__(self):
        self.ocr = PaddleOCR(use_angle_cls=True, lang='ch')
    
    def recognize(self, file_content, content_type):
        # 实现真实 OCR 识别逻辑
        pass
```

2. **EasyOCR**
```python
import easyocr

class EasyOCRService:
    def __init__(self):
        self.reader = easyocr.Reader(['ch_sim', 'en'])
    
    def recognize(self, file_content, content_type):
        # 实现识别逻辑
        pass
```

### 修改支持的文件类型

修改 `.env` 文件:
```env
SUPPORTED_FILE_TYPES=image/jpeg,image/png,application/pdf,image/tiff
MAX_FILE_SIZE=20971520
```

## 生产环境注意事项

1. **修改默认密码**
   - PostgreSQL 密码
   - MinIO 管理员密码
   - Redis 密码 (建议启用)

2. **修改 SECRET_KEY**
   ```env
   SECRET_KEY=your-strong-secret-key-at-least-32-characters
   ```

3. **配置 HTTPS**
   - 配置 Nginx SSL 证书
   - 设置 `MINIO_SECURE=true`

4. **数据备份**
   - PostgreSQL 定期备份
   - MinIO 数据定期备份

5. **监控告警**
   - 配置服务健康检查
   - 配置日志收集
   - 配置资源监控

## 常见问题

### 1. 服务启动失败
检查日志:
```bash
docker-compose logs -f [service_name]
```

### 2. 数据库连接失败
确保 PostgreSQL 服务已健康启动:
```bash
docker-compose exec postgres pg_isready -U invoice -d invoice_db
```

### 3. 文件上传失败
检查 MinIO 配置和 bucket:
```bash
# 访问 MinIO 控制台: http://localhost:9001
# 确认 invoices bucket 已创建
```

### 4. OCR 任务不执行
检查 Celery Worker 状态:
```bash
docker-compose logs -f ocr-worker
```

## 版本历史

- v1.0.0 (2024-01-15)
  - 初始版本发布
  - 支持发票上传识别
  - 支持历史记录查询
  - 支持统计看板
  - 支持 Docker 一键部署

## 许可证

MIT License

## 贡献指南

欢迎提交 Issue 和 Pull Request！
