"""
常量定义模块
定义系统中使用的常量、枚举值和配置
"""

# ============================================
# Agent 状态枚举
# ============================================
class AgentStatus:
    """Agent 状态枚举"""
    WAITING_DATA = "等待数据"
    IDLE = "空闲"
    RUNNING = "运行中"
    NEEDS_CONFIRMATION = "需要确认"
    COMPLETED = "已完成"
    ERROR = "异常"
    DEVELOPING = "开发中"


# ============================================
# 任务状态枚举
# ============================================
class TaskStatus:
    """任务状态枚举"""
    PENDING = "待处理"
    IN_PROGRESS = "进行中"
    COMPLETED = "已完成"
    FAILED = "失败"
    CANCELLED = "已取消"


# ============================================
# 优先级枚举
# ============================================
class Priority:
    """优先级枚举"""
    P0 = "P0"
    P1 = "P1"
    P2 = "P2"
    
    # 颜色映射（用于前端显示）
    COLORS = {
        P0: "🔴",
        P1: "🟡",
        P2: "🟢"
    }
    
    # 描述
    LABELS = {
        P0: "立即处理",
        P1: "尽快处理",
        P2: "观察处理"
    }


# ============================================
# 风险等级枚举
# ============================================
class RiskLevel:
    """风险等级枚举"""
    HIGH = "高"
    MEDIUM = "中"
    LOW = "低"
    
    # 颜色映射
    COLORS = {
        HIGH: "red",
        MEDIUM: "orange",
        LOW: "green"
    }


# ============================================
# 审批状态枚举
# ============================================
class ApprovalStatus:
    """审批状态枚举"""
    PENDING = "待确认"
    APPROVED = "已同意"
    REJECTED = "已拒绝"
    DEFERRED = "稍后处理"
    DELEGATED = "交给运营执行"


# ============================================
# 建议动作枚举
# ============================================
class ActionType:
    """建议动作枚举"""
    PAUSE = "暂停"
    LOWER_BID = "降低竞价"
    RAISE_BID = "提高竞价"
    ADD_EXACT = "加入 Exact"
    NEGATIVE = "否定"
    OBSERVE = "观察"
    OPTIMIZE_LISTING = "优化 Listing"
    REDUCE_COST = "降低产品成本"
    RAISE_PRICE = "提价"
    INCREASE_BUDGET = "增加预算"


# ============================================
# 对象类型枚举
# ============================================
class ObjectType:
    """对象类型枚举"""
    CAMPAIGN = "Campaign"
    KEYWORD = "Keyword"
    SEARCH_TERM = "Search Term"
    ASIN = "ASIN"


# ============================================
# 默认配置值
# ============================================
class DefaultConfig:
    """默认配置值"""
    # 默认目标 ACoS
    DEFAULT_TARGET_ACOS = 25.0  # %
    
    # 默认安全毛利率
    DEFAULT_SAFE_MARGIN = 10.0  # %
    
    # 默认最小数据量
    MIN_CLICKS_FOR_ANALYSIS = 10
    MIN_IMPRESSIONS_FOR_ANALYSIS = 100
    
    # 默认调整幅度
    BID_DECREASE_LARGE = 30  # ACoS 严重超标
    BID_DECREASE_MEDIUM = 20  # ACoS 偏高
    BID_DECREASE_SMALL = 10   # ACoS 略高
    BID_INCREASE = 15         # 转化好
    
    # 风险阈值
    ACOS_MULTIPLIER_HIGH = 1.8
    ACOS_MULTIPLIER_MEDIUM = 1.2
    ACOS_MULTIPLIER_LOW = 0.8


# ============================================
# Amazon 报表字段映射
# ============================================
class AmazonFieldMapping:
    """Amazon 广告报表常见字段映射"""
    
    # 核心指标字段（多种可能的字段名）
    IMPRESSIONS = [
        'impressions', 'Impressions', 'impression',
        'impressions 7 day total',
        '展示', '展示量'
    ]
    
    CLICKS = [
        'clicks', 'Clicks', 'click',
        'clicks 7 day total',
        '点击', '点击量'
    ]
    
    SPEND = [
        'spend', 'Spend', 'cost', 'Cost', 'totalSpend', 'totalCost',
        'Spend(USD)', 'Cost(USD)',
        '花费', '消耗', '广告花费'
    ]
    
    SALES = [
        'sales', 'Sales', 'totalSales', 'orderItemRevenue', 'productSales',
        '7 Day Total Sales', '14 Day Total Sales', '7 Day Total Sales ($)',
        '14 Day Total Sales ($)', 'Sales(USD)',
        '销售额', '销售', '订单销售额'
    ]
    
    ORDERS = [
        'orders', 'Orders', 'order', 'units', 'unitsOrdered',
        '7 Day Total Orders (#)', '14 Day Total Orders (#)',
        '7 Day Total Units (#)', '14 Day Total Units (#)',
        '订单', '订单数', '购买次数'
    ]
    
    # 对象标识字段
    CAMPAIGN = [
        'campaign', 'campaignName', 'campaign name', 'campaign-name',
        'Campaign', 'campaign-name',
        '广告活动', '活动'
    ]
    
    AD_GROUP = [
        'adGroup', 'adGroupName', 'ad group', 'ad group name',
        'Ad Group', 'ad-group',
        '广告组', '组'
    ]
    
    KEYWORD = [
        'keyword', 'keywordText', 'keyword text', 'customer search term',
        'search term', 'targeting', 'matchType',
        'Keyword', 'targeting', 'targetingExpression',
        '关键词', '投放'
    ]
    
    MATCH_TYPE = [
        'matchType', 'match type', 'Match Type',
        '匹配方式', '匹配类型'
    ]

    PLACEMENT = [
        'placement', 'Placement', 'placements', 'Placements',
        'placement classification', 'Placement Classification',
        '广告位', '展示位置', '投放位置'
    ]
    
    # SKU 成本表字段
    SKU = [
        'sku', 'SKU', 'sellerSku', 'seller_sku', 'item_sku',
        'SKU编号', '商品编码'
    ]
    
    ASIN = [
        'asin', 'ASIN', 'asin1',
        'ASIN'
    ]
    
    PRODUCT_NAME = [
        'productName', 'product name', 'productName', 'itemName', 'title',
        '产品名称', '商品名称', '标题'
    ]
    
    SELLING_PRICE = [
        'sellingPrice', 'selling_price', 'price', 'Price', 'salePrice',
        '售价', '销售价格', '价格'
    ]
    
    PRODUCT_COST = [
        'productCost', 'product_cost', 'cost', 'itemCost',
        '产品成本', '商品成本'
    ]
    
    FBA_FEE = [
        'fbaFee', 'fba_fee', 'fulfillmentFee',
        'FBA费用', '配送费'
    ]
    
    REFERRAL_FEE = [
        'referralFee', 'referral_fee', 'referral',
        '推荐费', '佣金'
    ]
    
    SHIPPING_COST = [
        'shippingCost', 'shipping_cost', 'shipping',
        '头程', '运费'
    ]
    
    OTHER_COST = [
        'otherCost', 'other_cost', 'otherFee', 'other_fee',
        '其他费用'
    ]
    
    TARGET_ACOS = [
        'targetAcos', 'target_acos', 'targetAcOs',
        '目标ACoS', '目标acos'
    ]
    
    MIN_MARGIN = [
        'minMarginRate', 'min_margin', 'safeMargin',
        '最低利润率', '安全毛利率'
    ]


# ============================================
# 报表类型枚举
# ============================================
class ReportType:
    """报表类型枚举"""
    SEARCH_TERM = "search_term"
    TARGETING = "targeting"
    CAMPAIGN = "campaign"
    ADVERTISED_PRODUCT = "advertised_product"
    SKU_COST = "sku_cost"
    
    LABELS = {
        SEARCH_TERM: "Search Term Report",
        TARGETING: "Targeting Report",
        CAMPAIGN: "Campaign Report",
        ADVERTISED_PRODUCT: "Advertised Product Report",
        SKU_COST: "SKU 成本表"
    }


# ============================================
# 文件相关常量
# ============================================
class FileConfig:
    """文件相关常量"""
    ALLOWED_EXTENSIONS = ['csv', 'xlsx', 'xls']
    MAX_FILE_SIZE_MB = 50
    ENCODING = 'utf-8-sig'  # 优先使用带 BOM 的 UTF-8
    FALLBACK_ENCODINGS = ['utf-8', 'gbk', 'gb2312', 'latin1']
