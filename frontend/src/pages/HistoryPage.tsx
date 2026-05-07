import { useState, useCallback } from 'react'
import {
  Card,
  Table,
  Tag,
  DatePicker,
  Input,
  InputNumber,
  Button,
  Space,
  Select,
  Modal,
  Descriptions,
  message,
  Divider,
} from 'antd'
import {
  EyeOutlined,
  EditOutlined,
  DownloadOutlined,
  ReloadOutlined,
  SearchOutlined,
  ClearOutlined,
} from '@ant-design/icons'
import { useQuery } from '@tanstack/react-query'
import type { Invoice } from '@/types'
import { invoiceApi, exportApi } from '@/api'
import { useInvoiceStore } from '@/store'
import dayjs from 'dayjs'
import type { Dayjs } from 'dayjs'

const { RangePicker } = DatePicker
const { Search } = Input

interface FilterForm {
  dateRange?: [Dayjs, Dayjs]
  sellerTaxNumber?: string
  minAmount?: number
  maxAmount?: number
  isDuplicate?: boolean
}

export default function HistoryPage() {
  const [currentPage, setCurrentPage] = useState(1)
  const [pageSize, setPageSize] = useState(20)
  const [filters, setFilters] = useState<FilterForm>({})
  const [selectedRowKeys, setSelectedRowKeys] = useState<React.Key[]>([])
  const [previewVisible, setPreviewVisible] = useState(false)
  const [previewInvoice, setPreviewInvoice] = useState<Invoice | null>(null)

  const { selectedInvoices, setSelectedInvoices } = useInvoiceStore()

  const buildQueryParams = useCallback(() => {
    const params: Record<string, any> = {
      page: currentPage,
      pageSize,
    }

    if (filters.dateRange && filters.dateRange.length === 2) {
      params.startDate = filters.dateRange[0].format('YYYY-MM-DD')
      params.endDate = filters.dateRange[1].format('YYYY-MM-DD')
    }

    if (filters.sellerTaxNumber) {
      params.sellerTaxNumber = filters.sellerTaxNumber
    }

    if (filters.minAmount !== undefined) {
      params.minAmount = filters.minAmount
    }

    if (filters.maxAmount !== undefined) {
      params.maxAmount = filters.maxAmount
    }

    if (filters.isDuplicate !== undefined) {
      params.isDuplicate = filters.isDuplicate
    }

    return params
  }, [currentPage, pageSize, filters])

  const { data, isLoading, refetch } = useQuery({
    queryKey: ['invoices', buildQueryParams()],
    queryFn: () => invoiceApi.getInvoices(buildQueryParams()),
  })

  const handleSearch = () => {
    setCurrentPage(1)
    refetch()
  }

  const handleReset = () => {
    setFilters({})
    setCurrentPage(1)
    setSelectedRowKeys([])
    setSelectedInvoices([])
    refetch()
  }

  const handleTableChange = (pagination: any) => {
    setCurrentPage(pagination.current)
    setPageSize(pagination.pageSize)
  }

  const handlePreview = (invoice: Invoice) => {
    setPreviewInvoice(invoice)
    setPreviewVisible(true)
  }

  const handleRowSelectionChange = (
    newSelectedRowKeys: React.Key[],
    selectedRows: Invoice[]
  ) => {
    setSelectedRowKeys(newSelectedRowKeys)
    setSelectedInvoices(selectedRows)
  }

  const [exportFormat, setExportFormat] = useState<string>('excel')

  const handleExport = async () => {
    if (selectedInvoices.length === 0) {
      message.warning('请先选择要导出的发票')
      return
    }

    Modal.confirm({
      title: '选择导出格式',
      content: (
        <Select
          defaultValue="excel"
          style={{ width: 200 }}
          onChange={(value) => setExportFormat(value)}
          options={[
            { value: 'excel', label: 'Excel (.xlsx)' },
            { value: 'csv', label: 'CSV (.csv)' },
            { value: 'json', label: 'JSON (.json)' },
          ]}
        />
      ),
      onOk: async () => {
        try {
          const blob = await exportApi.exportInvoices({
            invoiceIds: selectedInvoices.map((i) => i.id),
            format: exportFormat as any,
          })

          const url = URL.createObjectURL(blob)
          const a = document.createElement('a')
          a.href = url
          a.download = `invoices_${dayjs().format('YYYYMMDD_HHmmss')}.${exportFormat === 'excel' ? 'xlsx' : exportFormat}`
          document.body.appendChild(a)
          a.click()
          document.body.removeChild(a)
          URL.revokeObjectURL(url)

          message.success('导出成功')
        } catch (error) {
          message.error('导出失败')
        }
      },
    })
  }

  const columns = [
    {
      title: '发票代码',
      dataIndex: 'invoiceCode',
      key: 'invoiceCode',
      width: 140,
      render: (text: string) => text || '-',
    },
    {
      title: '发票号码',
      dataIndex: 'invoiceNumber',
      key: 'invoiceNumber',
      width: 120,
      render: (text: string) => text || '-',
    },
    {
      title: '开票日期',
      dataIndex: 'invoiceDate',
      key: 'invoiceDate',
      width: 120,
      render: (date: string) => (date ? dayjs(date).format('YYYY-MM-DD') : '-'),
    },
    {
      title: '销售方名称',
      dataIndex: 'sellerName',
      key: 'sellerName',
      width: 180,
      ellipsis: true,
      render: (text: string) => text || '-',
    },
    {
      title: '销售方税号',
      dataIndex: 'sellerTaxNumber',
      key: 'sellerTaxNumber',
      width: 180,
      ellipsis: true,
      render: (text: string) => text || '-',
    },
    {
      title: '价税合计',
      dataIndex: 'totalAmount',
      key: 'totalAmount',
      width: 120,
      align: 'right' as const,
      render: (amount: number) => `¥${Number(amount || 0).toFixed(2)}`,
    },
    {
      title: '识别准确率',
      dataIndex: 'recognitionAccuracy',
      key: 'recognitionAccuracy',
      width: 100,
      render: (accuracy: number) =>
        accuracy != null && accuracy !== undefined ? (
          <Tag color={Number(accuracy) >= 90 ? 'success' : Number(accuracy) >= 70 ? 'warning' : 'error'}>
            {Number(accuracy).toFixed(1)}%
          </Tag>
        ) : (
          '-'
        ),
    },
    {
      title: '状态',
      key: 'status',
      width: 100,
      render: (_: any, record: Invoice) => (
        <Space>
          {record.isDuplicate && <Tag color="warning">重复</Tag>}
          {record.isVerified && <Tag color="success">已校验</Tag>}
          {!record.isVerified && !record.isDuplicate && <Tag color="default">待校验</Tag>}
        </Space>
      ),
    },
    {
      title: '操作',
      key: 'action',
      width: 120,
      render: (_: any, record: Invoice) => (
        <Space>
          <Button
            type="text"
            icon={<EyeOutlined />}
            onClick={() => handlePreview(record)}
          />
          <Button type="text" icon={<EditOutlined />} />
        </Space>
      ),
    },
  ]

  const rowSelection = {
    selectedRowKeys,
    onChange: handleRowSelectionChange,
  }

  return (
    <div className="history-page">
      <Card title="筛选条件" className="filter-card">
        <Space wrap size="middle">
          <RangePicker
            placeholder={['开始日期', '结束日期']}
            value={filters.dateRange}
            onChange={(dates) => setFilters({ ...filters, dateRange: dates as [Dayjs, Dayjs] })}
          />
          <Search
            placeholder="销售方税号"
            allowClear
            style={{ width: 200 }}
            value={filters.sellerTaxNumber}
            onChange={(e) => setFilters({ ...filters, sellerTaxNumber: e.target.value })}
          />
          <InputNumber
            placeholder="最小金额"
            prefix="¥"
            style={{ width: 140 }}
            value={filters.minAmount}
            onChange={(value) => setFilters({ ...filters, minAmount: value || undefined })}
          />
          <InputNumber
            placeholder="最大金额"
            prefix="¥"
            style={{ width: 140 }}
            value={filters.maxAmount}
            onChange={(value) => setFilters({ ...filters, maxAmount: value || undefined })}
          />
          <Select
            placeholder="是否重复"
            style={{ width: 120 }}
            allowClear
            value={filters.isDuplicate}
            onChange={(value) => setFilters({ ...filters, isDuplicate: value })}
            options={[
              { value: true, label: '是' },
              { value: false, label: '否' },
            ]}
          />
          <Button type="primary" icon={<SearchOutlined />} onClick={handleSearch}>
            搜索
          </Button>
          <Button icon={<ClearOutlined />} onClick={handleReset}>
            重置
          </Button>
          <Button icon={<ReloadOutlined />} onClick={() => refetch()}>
            刷新
          </Button>
        </Space>
      </Card>

      <Card
        title={
          <Space>
            <span>识别历史记录</span>
            {data && <Tag color="blue">共 {data.total} 条</Tag>}
          </Space>
        }
        extra={
          <Space>
            {selectedInvoices.length > 0 && (
              <>
                <Button icon={<DownloadOutlined />} onClick={handleExport}>
                  导出选中 ({selectedInvoices.length})
                </Button>
                <Button onClick={() => setSelectedRowKeys([])}>取消选择</Button>
              </>
            )}
          </Space>
        }
      >
        <Table
          rowKey="id"
          columns={columns}
          dataSource={data?.items}
          loading={isLoading}
          rowSelection={rowSelection}
          pagination={{
            current: currentPage,
            pageSize,
            total: data?.total || 0,
            showSizeChanger: true,
            showQuickJumper: true,
            showTotal: (total) => `共 ${total} 条`,
          }}
          onChange={handleTableChange}
          scroll={{ x: 1400 }}
        />
      </Card>

      <Modal
        title="发票详情"
        open={previewVisible}
        onCancel={() => setPreviewVisible(false)}
        footer={[
          <Button key="close" onClick={() => setPreviewVisible(false)}>
            关闭
          </Button>,
        ]}
        width={900}
      >
        {previewInvoice && (
          <div>
            {previewInvoice.originalFileUrl && (
              <Card size="small" title="原始凭证" style={{ marginBottom: 16 }}>
                <img
                  src={previewInvoice.originalFileUrl}
                  alt="发票图片"
                  style={{ maxWidth: '100%', maxHeight: 300, display: 'block', margin: '0 auto' }}
                />
              </Card>
            )}

            <Descriptions bordered size="small" column={2}>
              <Descriptions.Item label="发票代码">
                {previewInvoice.invoiceCode || '-'}
              </Descriptions.Item>
              <Descriptions.Item label="发票号码">
                {previewInvoice.invoiceNumber || '-'}
              </Descriptions.Item>
              <Descriptions.Item label="开票日期">
                {previewInvoice.invoiceDate
                  ? dayjs(previewInvoice.invoiceDate).format('YYYY-MM-DD')
                  : '-'}
              </Descriptions.Item>
              <Descriptions.Item label="发票类型">
                {previewInvoice.invoiceType || '-'}
              </Descriptions.Item>
              <Descriptions.Item label="购买方名称">
                {previewInvoice.buyerName || '-'}
              </Descriptions.Item>
              <Descriptions.Item label="购买方税号">
                {previewInvoice.buyerTaxNumber || '-'}
              </Descriptions.Item>
              <Descriptions.Item label="销售方名称">
                {previewInvoice.sellerName || '-'}
              </Descriptions.Item>
              <Descriptions.Item label="销售方税号">
                {previewInvoice.sellerTaxNumber || '-'}
              </Descriptions.Item>
              <Descriptions.Item label="不含税金额" span={2}>
                ¥{Number(previewInvoice.amount || 0).toFixed(2)}
              </Descriptions.Item>
              <Descriptions.Item label="税额">
                ¥{Number(previewInvoice.taxAmount || 0).toFixed(2)}
              </Descriptions.Item>
              <Descriptions.Item label="价税合计">
                ¥{Number(previewInvoice.totalAmount || 0).toFixed(2)}
              </Descriptions.Item>
              <Descriptions.Item label="税率">
                {previewInvoice.taxRate ? `${previewInvoice.taxRate}%` : '-'}
              </Descriptions.Item>
              <Descriptions.Item label="备注">
                {previewInvoice.remark || '-'}
              </Descriptions.Item>
              <Descriptions.Item label="识别准确率">
                {previewInvoice.recognitionAccuracy != null
                  ? `${Number(previewInvoice.recognitionAccuracy).toFixed(1)}%`
                  : '-'}
              </Descriptions.Item>
              <Descriptions.Item label="识别耗时">
                {previewInvoice.recognitionTimeMs
                  ? `${(Number(previewInvoice.recognitionTimeMs) / 1000).toFixed(1)}秒`
                  : '-'}
              </Descriptions.Item>
              <Descriptions.Item label="创建时间">
                {previewInvoice.createdAt
                  ? dayjs(previewInvoice.createdAt).format('YYYY-MM-DD HH:mm:ss')
                  : '-'}
              </Descriptions.Item>
              <Descriptions.Item label="是否重复">
                {previewInvoice.isDuplicate ? (
                  <Tag color="warning">是</Tag>
                ) : (
                  <Tag color="success">否</Tag>
                )}
              </Descriptions.Item>
            </Descriptions>

            {previewInvoice.items && previewInvoice.items.length > 0 && (
              <>
                <Divider>商品明细</Divider>
                <Table
                  dataSource={previewInvoice.items}
                  rowKey="id"
                  size="small"
                  pagination={false}
                  columns={[
                    { title: '行号', dataIndex: 'lineNumber', width: 60 },
                    { title: '商品名称', dataIndex: 'itemName' },
                    { title: '规格型号', dataIndex: 'specification' },
                    { title: '单位', dataIndex: 'unit', width: 60 },
                    { title: '数量', dataIndex: 'quantity', width: 80 },
                    { title: '单价', dataIndex: 'unitPrice', width: 100 },
                    { title: '金额', dataIndex: 'amount', width: 100 },
                    { title: '税率', dataIndex: 'taxRate', width: 60 },
                    { title: '税额', dataIndex: 'taxAmount', width: 100 },
                  ]}
                />
              </>
            )}
          </div>
        )}
      </Modal>
    </div>
  )
}
