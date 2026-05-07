import { useState } from 'react'
import {
  Card,
  Row,
  Col,
  Statistic,
  DatePicker,
  Select,
  Space,
  Table,
  Tag,
  Progress,
} from 'antd'
import {
  FileTextOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  WarningOutlined,
  ClockCircleOutlined,
  PercentageOutlined,
} from '@ant-design/icons'
import { useQuery } from '@tanstack/react-query'
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
} from 'recharts'
import { statisticsApi } from '@/api'
import type { Dayjs } from 'dayjs'

const { RangePicker } = DatePicker

export default function StatisticsPage() {
  const [dateRange, setDateRange] = useState<[Dayjs, Dayjs] | undefined>(undefined)
  const [chartType, setChartType] = useState<'line' | 'bar'>('line')

  const buildQueryParams = () => {
    const params: Record<string, string> = {}
    if (dateRange && dateRange.length === 2) {
      params.startDate = dateRange[0].format('YYYY-MM-DD')
      params.endDate = dateRange[1].format('YYYY-MM-DD')
    }
    return params
  }

  const { data: overviewData, isLoading: overviewLoading } = useQuery({
    queryKey: ['statistics-overview', buildQueryParams()],
    queryFn: () =>
      statisticsApi.getOverview(
        buildQueryParams().startDate,
        buildQueryParams().endDate
      ),
  })

  const { data: dailyData, isLoading: dailyLoading } = useQuery({
    queryKey: ['statistics-daily', buildQueryParams()],
    queryFn: () =>
      statisticsApi.getDailyStatistics(
        buildQueryParams().startDate,
        buildQueryParams().endDate
      ),
  })

  const chartData =
    dailyData?.dailyStatistics.map((item) => ({
      date: item.date,
      识别总量: item.totalRecognitions,
      成功识别: item.successfulRecognitions,
      失败识别: item.failedRecognitions,
      平均准确率: item.averageAccuracy,
      平均耗时: item.averageRecognitionTimeMs / 1000,
    })) || []

  const fieldAccuracyData =
    dailyData?.fieldAccuracy.map((item) => ({
      name: item.fieldName,
      准确率: item.accuracy,
      正确数量: item.correctCount,
      总数量: item.totalCount,
    })) || []

  const pieData = overviewData
    ? [
        { name: '成功识别', value: overviewData.successfulRecognitions, color: '#52c41a' },
        { name: '失败识别', value: overviewData.failedRecognitions, color: '#ff4d4f' },
        { name: '重复发票', value: overviewData.duplicatesFound, color: '#ff7a18' },
      ]
    : []

  const accuracyTableColumns = [
    {
      title: '字段名称',
      dataIndex: 'name',
      key: 'name',
    },
    {
      title: '识别数量',
      dataIndex: '总数量',
      key: 'total',
      align: 'right' as const,
    },
    {
      title: '正确数量',
      dataIndex: '正确数量',
      key: 'correct',
      align: 'right' as const,
    },
    {
      title: '准确率',
      dataIndex: '准确率',
      key: 'accuracy',
      render: (accuracy: number) => (
        <div style={{ minWidth: 200 }}>
          <Progress
            percent={accuracy}
            status={accuracy >= 90 ? 'success' : accuracy >= 70 ? 'normal' : 'exception'}
            size="small"
            format={(p) => `${p?.toFixed(1)}%`}
          />
        </div>
      ),
    },
  ]

  const dailyTableColumns = [
    {
      title: '日期',
      dataIndex: 'date',
      key: 'date',
    },
    {
      title: '识别总量',
      dataIndex: '识别总量',
      key: 'total',
      align: 'right' as const,
      render: (v: number) => <Tag color="blue">{v}</Tag>,
    },
    {
      title: '成功识别',
      dataIndex: '成功识别',
      key: 'success',
      align: 'right' as const,
      render: (v: number) => <Tag color="success">{v}</Tag>,
    },
    {
      title: '失败识别',
      dataIndex: '失败识别',
      key: 'failed',
      align: 'right' as const,
      render: (v: number) => <Tag color="error">{v}</Tag>,
    },
    {
      title: '平均准确率',
      dataIndex: '平均准确率',
      key: 'accuracy',
      render: (v: number) => (
        <Progress
          percent={v}
          size="small"
          style={{ width: 100 }}
          format={(p) => `${p?.toFixed(1)}%`}
        />
      ),
    },
    {
      title: '平均耗时',
      dataIndex: '平均耗时',
      key: 'time',
      render: (v: number) => `${Number(v || 0).toFixed(2)}秒`,
    },
  ]

  return (
    <div className="statistics-page">
      <Card>
        <Space size="middle">
          <RangePicker
            placeholder={['开始日期', '结束日期']}
            value={dateRange}
            onChange={(dates) => setDateRange(dates as [Dayjs, Dayjs] | undefined)}
          />
          <Select
            value={chartType}
            onChange={setChartType}
            style={{ width: 120 }}
            options={[
              { value: 'line', label: '折线图' },
              { value: 'bar', label: '柱状图' },
            ]}
          />
        </Space>
      </Card>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={12} sm={12} md={6}>
          <Card className="stat-card" loading={overviewLoading}>
            <Statistic
              title="识别总量"
              value={overviewData?.totalRecognitions || 0}
              prefix={<FileTextOutlined />}
              valueStyle={{ color: '#ff7a18' }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={12} md={6}>
          <Card className="stat-card" loading={overviewLoading}>
            <Statistic
              title="成功识别"
              value={overviewData?.successfulRecognitions || 0}
              prefix={<CheckCircleOutlined />}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={12} md={6}>
          <Card className="stat-card" loading={overviewLoading}>
            <Statistic
              title="失败识别"
              value={overviewData?.failedRecognitions || 0}
              prefix={<CloseCircleOutlined />}
              valueStyle={{ color: '#ff4d4f' }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={12} md={6}>
          <Card className="stat-card" loading={overviewLoading}>
            <Statistic
              title="重复发票"
              value={overviewData?.duplicatesFound || 0}
              prefix={<WarningOutlined />}
              valueStyle={{ color: '#ff7a18' }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24} sm={24} md={12}>
          <Card className="stat-card" loading={overviewLoading}>
            <Statistic
              title="平均准确率"
              value={overviewData?.averageAccuracy || 0}
              suffix="%"
              prefix={<PercentageOutlined />}
              valueStyle={{ color: '#722ed1' }}
              precision={2}
            />
          </Card>
        </Col>
        <Col xs={24} sm={24} md={12}>
          <Card className="stat-card" loading={overviewLoading}>
            <Statistic
              title="平均识别耗时"
              value={overviewData?.averageRecognitionTimeMs || 0}
              suffix="毫秒"
              prefix={<ClockCircleOutlined />}
              valueStyle={{ color: '#13c2c2' }}
              formatter={(value) => `${((Number(value) || 0) / 1000).toFixed(2)}秒`}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24} sm={24} md={16}>
          <Card title="每日识别趋势" className="chart-card" loading={dailyLoading}>
            <ResponsiveContainer width="100%" height={350}>
              {chartType === 'line' ? (
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis yAxisId="left" />
                  <YAxis yAxisId="right" orientation="right" />
                  <Tooltip />
                  <Legend />
                  <Line
                    yAxisId="left"
                    type="monotone"
                    dataKey="识别总量"
                    stroke="#ff7a18"
                    strokeWidth={2}
                    dot={{ r: 4 }}
                    activeDot={{ r: 6 }}
                  />
                  <Line
                    yAxisId="left"
                    type="monotone"
                    dataKey="成功识别"
                    stroke="#52c41a"
                    strokeWidth={2}
                    dot={{ r: 4 }}
                  />
                  <Line
                    yAxisId="left"
                    type="monotone"
                    dataKey="失败识别"
                    stroke="#ff4d4f"
                    strokeWidth={2}
                    dot={{ r: 4 }}
                  />
                  <Line
                    yAxisId="right"
                    type="monotone"
                    dataKey="平均准确率"
                    stroke="#722ed1"
                    strokeWidth={2}
                    strokeDasharray="5 5"
                    dot={{ r: 4 }}
                  />
                </LineChart>
              ) : (
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="识别总量" fill="#ff7a18" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="成功识别" fill="#52c41a" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="失败识别" fill="#ff4d4f" radius={[4, 4, 0, 0]} />
                </BarChart>
              )}
            </ResponsiveContainer>
          </Card>
        </Col>

        <Col xs={24} sm={24} md={8}>
          <Card title="识别状态分布" className="chart-card" loading={overviewLoading}>
            <ResponsiveContainer width="100%" height={350}>
              <PieChart>
                <Pie
                  data={pieData}
                  cx="50%"
                  cy="50%"
                  labelLine={true}
                  label={({ name, percent, x, y }) => {
                    const offsetX = x > 200 ? 12 : -12
                    return (
                      <text
                        x={x + offsetX}
                        y={y}
                        fill="#333"
                        textAnchor={x > 200 ? 'start' : 'end'}
                        dominantBaseline="central"
                        fontSize={13}
                      >
                        {name} {(percent * 100).toFixed(0)}%
                      </text>
                    )
                  }}
                  outerRadius={90}
                  innerRadius={40}
                  fill="#8884d8"
                  dataKey="value"
                  paddingAngle={2}
                >
                  {pieData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </Card>
        </Col>
      </Row>

      <Card
        title="字段准确率统计"
        className="chart-card"
        loading={dailyLoading}
        style={{ marginTop: 16 }}
      >
        <Table
          columns={accuracyTableColumns}
          dataSource={fieldAccuracyData}
          rowKey="name"
          pagination={false}
        />
      </Card>

      <Card
        title="每日统计详情"
        className="chart-card"
        loading={dailyLoading}
        style={{ marginTop: 16 }}
      >
        <Table
          columns={dailyTableColumns}
          dataSource={chartData}
          rowKey="date"
          pagination={{
            pageSize: 10,
            showTotal: (total) => `共 ${total} 天`,
          }}
        />
      </Card>
    </div>
  )
}
