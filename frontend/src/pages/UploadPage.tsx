import { useState, useRef, useCallback, useEffect } from 'react'
import {
  Card,
  Button,
  Progress,
  Skeleton,
  Table,
  Tag,
  Modal,
  Form,
  Input,
  InputNumber,
  DatePicker,
  Descriptions,
  Space,
  Divider,
  Row,
  Col,
  message,
  Popconfirm,
  Radio,
  Empty,
  Checkbox,
} from 'antd'
import {
  InboxOutlined,
  EyeOutlined,
  EditOutlined,
  DeleteOutlined,
  ReloadOutlined,
  DownloadOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  LoadingOutlined,
  ClockCircleOutlined,
} from '@ant-design/icons'
import type { FileUploadItem } from '@/types'
import { useUploadStore, useInvoiceStore } from '@/store'
import { uploadApi, exportApi, invoiceApi } from '@/api'
import dayjs from 'dayjs'
import './UploadPage.css'

const SUPPORTED_TYPES = ['image/jpeg', 'image/png', 'application/pdf']
const MAX_FILE_SIZE = 10 * 1024 * 1024

export default function UploadPage() {
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [isDragging, setIsDragging] = useState(false)
  const [editingItem, setEditingItem] = useState<FileUploadItem | null>(null)
  const [isEditModalOpen, setIsEditModalOpen] = useState(false)
  const [form] = Form.useForm()
  const [previewVisible, setPreviewVisible] = useState(false)
  const [previewInvoice, setPreviewInvoice] = useState<any>(null)
  const [pollingIntervals, setPollingIntervals] = useState<Record<string, ReturnType<typeof setInterval>>>({})

  const { uploadItems, addUploadItems, updateUploadItem, removeUploadItem, clearUploadItems } =
    useUploadStore()
  const { selectedInvoices, toggleInvoiceSelection, setSelectedInvoices } = useInvoiceStore()

  const validateFile = (file: File): { valid: boolean; message?: string } => {
    if (!SUPPORTED_TYPES.includes(file.type)) {
      return {
        valid: false,
        message: `不支持的文件格式: ${file.type}。支持 JPG、PNG、PDF 格式。`,
      }
    }

    if (file.size > MAX_FILE_SIZE) {
      return {
        valid: false,
        message: `文件 ${file.name} 超过最大限制 10MB。`,
      }
    }

    return { valid: true }
  }

  const handleFiles = useCallback(
    async (files: File[]) => {
      const validFiles: FileUploadItem[] = []
      const errors: string[] = []

      for (const file of files) {
        const validation = validateFile(file)
        if (validation.valid) {
          validFiles.push({
            uid: Math.random().toString(36).substring(2, 11),
            name: file.name,
            status: 'uploading',
            file,
            percent: 0,
          })
        } else {
          errors.push(validation.message!)
        }
      }

      if (errors.length > 0) {
        message.error(errors.join('\n'))
      }

      if (validFiles.length > 0) {
        addUploadItems(validFiles)
        await uploadAndProcessFiles(validFiles)
      }
    },
    [addUploadItems]
  )

  const uploadAndProcessFiles = async (items: FileUploadItem[]) => {
    const files = items.map((item) => item.file)

    try {
      items.forEach((item) => {
        updateUploadItem(item.uid, { percent: 50, status: 'uploading' })
      })

      const response = await uploadApi.uploadFiles(files)

      items.forEach((item, index) => {
        const taskId = response.taskIds[index]
        updateUploadItem(item.uid, {
          taskId,
          percent: 100,
          status: 'recognizing',
        })

        startPolling(item.uid, taskId)
      })

      message.success(`已提交 ${response.totalFiles} 个文件进行识别`)
    } catch (error) {
      items.forEach((item) => {
        updateUploadItem(item.uid, {
          status: 'error',
          errorMessage: '上传失败',
        })
      })
      message.error('上传失败，请重试')
    }
  }

  const startPolling = (uid: string, taskId: string) => {
    const interval = setInterval(async () => {
      try {
        const result = await uploadApi.getRecognitionResult(taskId)

        if (result.status === 'SUCCESS') {
          updateUploadItem(uid, {
            status: 'success',
            invoice: result.invoice,
            recognitionTimeMs: result.recognitionTimeMs,
          })
          clearInterval(interval)
          setPollingIntervals((prev) => {
            const newIntervals = { ...prev }
            delete newIntervals[uid]
            return newIntervals
          })
        } else if (result.status === 'FAILED') {
          updateUploadItem(uid, {
            status: 'failed',
            errorMessage: result.errorMessage,
          })
          clearInterval(interval)
          setPollingIntervals((prev) => {
            const newIntervals = { ...prev }
            delete newIntervals[uid]
            return newIntervals
          })
        }
      } catch (error) {
        console.error('Polling error:', error)
      }
    }, 2000)

    setPollingIntervals((prev) => ({
      ...prev,
      [uid]: interval,
    }))
  }

  useEffect(() => {
    return () => {
      Object.values(pollingIntervals).forEach((interval) => clearInterval(interval))
    }
  }, [pollingIntervals])

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(true)
  }

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(false)
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(false)

    const files = Array.from(e.dataTransfer.files)
    handleFiles(files)
  }

  const handleFileInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || [])
    handleFiles(files)
    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  const handleClick = () => {
    fileInputRef.current?.click()
  }

  const handleDelete = (uid: string) => {
    const interval = pollingIntervals[uid]
    if (interval) {
      clearInterval(interval)
      setPollingIntervals((prev) => {
        const newIntervals = { ...prev }
        delete newIntervals[uid]
        return newIntervals
      })
    }

    removeUploadItem(uid)
    message.success('已删除')
  }

  const handleRetry = async (item: FileUploadItem) => {
    if (item.taskId) {
      const interval = pollingIntervals[item.uid]
      if (interval) {
        clearInterval(interval)
      }
    }

    updateUploadItem(item.uid, {
      status: 'recognizing',
      errorMessage: undefined,
    })

    try {
      const response = await uploadApi.uploadFiles([item.file])
      const taskId = response.taskIds[0]

      updateUploadItem(item.uid, { taskId })
      startPolling(item.uid, taskId)
      message.success('已重新提交识别')
    } catch (error) {
      updateUploadItem(item.uid, {
        status: 'failed',
        errorMessage: '重试失败',
      })
      message.error('重试失败')
    }
  }

  const handleEdit = (item: FileUploadItem) => {
    setEditingItem(item)
    if (item.invoice) {
      form.setFieldsValue({
        invoiceCode: item.invoice.invoiceCode,
        invoiceNumber: item.invoice.invoiceNumber,
        invoiceDate: item.invoice.invoiceDate ? dayjs(item.invoice.invoiceDate) : undefined,
        buyerName: item.invoice.buyerName,
        buyerTaxNumber: item.invoice.buyerTaxNumber,
        sellerName: item.invoice.sellerName,
        sellerTaxNumber: item.invoice.sellerTaxNumber,
        amount: item.invoice.amount,
        taxAmount: item.invoice.taxAmount,
        totalAmount: item.invoice.totalAmount,
        taxRate: item.invoice.taxRate,
        remark: item.invoice.remark,
      })
    }
    setIsEditModalOpen(true)
  }

  const [exportFormat, setExportFormat] = useState<string>('excel')

  const handleEditSubmit = async (values: any) => {
    if (!editingItem?.invoice) return

    try {
      if (editingItem.invoice.id) {
        const updatedData = {
          invoiceCode: values.invoiceCode,
          invoiceNumber: values.invoiceNumber,
          invoiceDate: values.invoiceDate?.toISOString(),
          buyerName: values.buyerName,
          buyerTaxNumber: values.buyerTaxNumber,
          sellerName: values.sellerName,
          sellerTaxNumber: values.sellerTaxNumber,
          amount: values.amount,
          taxAmount: values.taxAmount,
          totalAmount: values.totalAmount,
          taxRate: values.taxRate,
          remark: values.remark,
          isVerified: true,
        }
        await invoiceApi.updateInvoice(editingItem.invoice.id, updatedData)
      }

      const updatedInvoice = {
        ...editingItem.invoice,
        invoiceCode: values.invoiceCode,
        invoiceNumber: values.invoiceNumber,
        invoiceDate: values.invoiceDate?.toISOString(),
        buyerName: values.buyerName,
        buyerTaxNumber: values.buyerTaxNumber,
        sellerName: values.sellerName,
        sellerTaxNumber: values.sellerTaxNumber,
        amount: values.amount,
        taxAmount: values.taxAmount,
        totalAmount: values.totalAmount,
        taxRate: values.taxRate,
        remark: values.remark,
        isVerified: true,
      }

      updateUploadItem(editingItem.uid, {
        invoice: updatedInvoice,
      })

      setIsEditModalOpen(false)
      message.success('修改已保存')
    } catch (error) {
      message.error('保存失败')
    }
  }

  const handlePreview = (invoice: any) => {
    setPreviewInvoice(invoice)
    setPreviewVisible(true)
  }

  const handleExport = async () => {
    if (selectedInvoices.length === 0) {
      message.warning('请先选择要导出的发票')
      return
    }

    Modal.confirm({
      title: '导出选择',
      content: (
        <Radio.Group
          defaultValue="excel"
          onChange={(e) => setExportFormat(e.target.value)}
          buttonStyle="solid"
        >
          <Radio.Button value="excel">Excel</Radio.Button>
          <Radio.Button value="csv">CSV</Radio.Button>
          <Radio.Button value="json">JSON</Radio.Button>
        </Radio.Group>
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

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'success':
        return <CheckCircleOutlined style={{ color: '#52c41a' }} />
      case 'failed':
        return <CloseCircleOutlined style={{ color: '#ff4d4f' }} />
      case 'recognizing':
        return <LoadingOutlined style={{ color: '#ff7a18' }} />
      case 'uploading':
        return <LoadingOutlined style={{ color: '#ff7a18' }} />
      default:
        return <ClockCircleOutlined style={{ color: '#999' }} />
    }
  }

  const getStatusTag = (status: string) => {
    const statusMap: Record<string, { color: string; text: string }> = {
      success: { color: 'success', text: '识别成功' },
      failed: { color: 'error', text: '识别失败' },
      recognizing: { color: 'processing', text: '识别中' },
      uploading: { color: 'processing', text: '上传中' },
      pending: { color: 'default', text: '待处理' },
    }

    const { color, text } = statusMap[status] || statusMap.pending
    return <Tag color={color}>{text}</Tag>
  }

  const successfulInvoices = uploadItems.filter(
    (item) => item.status === 'success' && item.invoice
  )

  return (
    <div className="upload-page">
      <Card title="发票上传识别" className="upload-card">
        <div
          className={`upload-area ${isDragging ? 'dragover' : ''}`}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          onClick={handleClick}
        >
          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept=".jpg,.jpeg,.png,.pdf"
            style={{ display: 'none' }}
            onChange={handleFileInputChange}
          />
          <InboxOutlined className="upload-icon" />
          <p className="upload-text">点击或拖拽文件到此区域上传</p>
          <p className="upload-hint">支持 JPG、PNG、PDF 格式，单文件最大 10MB</p>
        </div>
      </Card>

      {uploadItems.length > 0 && (
        <Card
          title={`识别任务 (${uploadItems.length})`}
          extra={
            <Space>
              {successfulInvoices.length > 0 && (
                <>
                  <Button
                    icon={<DownloadOutlined />}
                    onClick={handleExport}
                    disabled={selectedInvoices.length === 0}
                  >
                    导出选中 ({selectedInvoices.length})
                  </Button>
                  <Button
                    onClick={() => setSelectedInvoices(successfulInvoices.map((i) => i.invoice!))}
                  >
                    全选
                  </Button>
                </>
              )}
              <Popconfirm title="确定要清空所有任务吗？" onConfirm={clearUploadItems}>
                <Button danger>清空</Button>
              </Popconfirm>
            </Space>
          }
        >
          {uploadItems.map((item) => (
            <Card
              key={item.uid}
              size="small"
              className={`progress-card ${item.status === 'recognizing' ? 'skeleton-card' : ''}`}
              title={
                <Space>
                  {getStatusIcon(item.status)}
                  <span>{item.name}</span>
                  {getStatusTag(item.status)}
                  {item.invoice?.isDuplicate && (
                    <Tag color="warning">重复发票</Tag>
                  )}
                  {item.invoice?.recognitionAccuracy != null && (
                    <Tag>准确率: {Number(item.invoice.recognitionAccuracy).toFixed(1)}%</Tag>
                  )}
                  {item.recognitionTimeMs != null && (
                    <Tag>耗时: {(Number(item.recognitionTimeMs) / 1000).toFixed(1)}s</Tag>
                  )}
                </Space>
              }
              extra={
                <Space>
                  {item.status === 'success' && item.invoice && (
                    <>
                      <Checkbox
                        checked={selectedInvoices.some((i) => i.id === item.invoice!.id)}
                        onChange={() => toggleInvoiceSelection(item.invoice!)}
                      />
                      <Button
                        type="text"
                        icon={<EyeOutlined />}
                        onClick={() => handlePreview(item.invoice!)}
                      >
                        查看
                      </Button>
                      <Button
                        type="text"
                        icon={<EditOutlined />}
                        onClick={() => handleEdit(item)}
                      >
                        校对
                      </Button>
                    </>
                  )}
                  {item.status === 'failed' && (
                    <Button
                      type="text"
                      icon={<ReloadOutlined />}
                      onClick={() => handleRetry(item)}
                    >
                      重试
                    </Button>
                  )}
                  <Button
                    type="text"
                    danger
                    icon={<DeleteOutlined />}
                    onClick={() => handleDelete(item.uid)}
                  >
                    删除
                  </Button>
                </Space>
              }
            >
              {item.status === 'recognizing' ? (
                <Skeleton active paragraph={{ rows: 4 }} />
              ) : item.status === 'uploading' ? (
                <Progress percent={item.percent} />
              ) : item.status === 'failed' ? (
                <p style={{ color: '#ff4d4f' }}>{item.errorMessage || '识别失败'}</p>
              ) : item.invoice ? (
                <div>
                  <Descriptions size="small" column={4}>
                    <Descriptions.Item label="发票代码">
                      {item.invoice.invoiceCode || '-'}
                    </Descriptions.Item>
                    <Descriptions.Item label="发票号码">
                      {item.invoice.invoiceNumber || '-'}
                    </Descriptions.Item>
                    <Descriptions.Item label="开票日期">
                      {item.invoice.invoiceDate
                        ? dayjs(item.invoice.invoiceDate).format('YYYY-MM-DD')
                        : '-'}
                    </Descriptions.Item>
                    <Descriptions.Item label="价税合计">
                      ¥{Number(item.invoice.totalAmount || 0).toFixed(2)}
                    </Descriptions.Item>
                    <Descriptions.Item label="销售方">
                      {item.invoice.sellerName || '-'}
                    </Descriptions.Item>
                    <Descriptions.Item label="销售方税号">
                      {item.invoice.sellerTaxNumber || '-'}
                    </Descriptions.Item>
                    <Descriptions.Item label="购买方">
                      {item.invoice.buyerName || '-'}
                    </Descriptions.Item>
                    <Descriptions.Item label="税额">
                      ¥{Number(item.invoice.taxAmount || 0).toFixed(2)}
                    </Descriptions.Item>
                  </Descriptions>

                  {item.invoice.items && item.invoice.items.length > 0 && (
                    <>
                      <Divider>商品明细</Divider>
                      <Table
                        dataSource={item.invoice.items}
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
              ) : null}
            </Card>
          ))}
        </Card>
      )}

      {uploadItems.length === 0 && (
        <Card>
          <Empty
            description="暂无识别任务，请上传发票图片"
            image={Empty.PRESENTED_IMAGE_SIMPLE}
          />
        </Card>
      )}

      <Modal
        title="人工校对"
        open={isEditModalOpen}
        onCancel={() => setIsEditModalOpen(false)}
        onOk={() => form.submit()}
        width={800}
      >
        <Form form={form} layout="vertical" onFinish={handleEditSubmit}>
          <Row gutter={16}>
            <Col span={6}>
              <Form.Item label="发票代码" name="invoiceCode">
                <Input placeholder="请输入发票代码" />
              </Form.Item>
            </Col>
            <Col span={6}>
              <Form.Item label="发票号码" name="invoiceNumber">
                <Input placeholder="请输入发票号码" />
              </Form.Item>
            </Col>
            <Col span={6}>
              <Form.Item label="开票日期" name="invoiceDate">
                <DatePicker style={{ width: '100%' }} />
              </Form.Item>
            </Col>
            <Col span={6}>
              <Form.Item label="税率(%)" name="taxRate">
                <InputNumber style={{ width: '100%' }} min={0} max={100} />
              </Form.Item>
            </Col>
          </Row>

          <Divider>购买方信息</Divider>
          <Row gutter={16}>
            <Col span={12}>
              <Form.Item label="购买方名称" name="buyerName">
                <Input placeholder="请输入购买方名称" />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item label="购买方税号" name="buyerTaxNumber">
                <Input placeholder="请输入购买方税号" />
              </Form.Item>
            </Col>
          </Row>

          <Divider>销售方信息</Divider>
          <Row gutter={16}>
            <Col span={12}>
              <Form.Item label="销售方名称" name="sellerName">
                <Input placeholder="请输入销售方名称" />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item label="销售方税号" name="sellerTaxNumber">
                <Input placeholder="请输入销售方税号" />
              </Form.Item>
            </Col>
          </Row>

          <Divider>金额信息</Divider>
          <Row gutter={16}>
            <Col span={8}>
              <Form.Item label="不含税金额" name="amount">
                <InputNumber style={{ width: '100%' }} min={0} precision={2} />
              </Form.Item>
            </Col>
            <Col span={8}>
              <Form.Item label="税额" name="taxAmount">
                <InputNumber style={{ width: '100%' }} min={0} precision={2} />
              </Form.Item>
            </Col>
            <Col span={8}>
              <Form.Item label="价税合计" name="totalAmount">
                <InputNumber style={{ width: '100%' }} min={0} precision={2} />
              </Form.Item>
            </Col>
          </Row>

          <Form.Item label="备注" name="remark">
            <Input.TextArea rows={2} placeholder="请输入备注" />
          </Form.Item>
        </Form>
      </Modal>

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
                  className="image-preview"
                  style={{ maxWidth: '100%', maxHeight: 300 }}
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
