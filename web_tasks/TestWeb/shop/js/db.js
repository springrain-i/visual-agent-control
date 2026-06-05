// ==================== 数据库模块 ====================
const DB = {
  // 初始化商品数据
  init() {
    if (!localStorage.getItem('ecommerce_products')) {
      const products = [
        { id: 1, name: "无线蓝牙耳机", price: 299, category: "电子产品", description: "高品质主动降噪蓝牙耳机，续航长达30小时，支持快充。采用蓝牙5.2技术，连接稳定，音质清晰。", image: "../images/headphones.png", specs: { "品牌": "SoundMax", "重量": "50g", "续航": "30小时", "蓝牙版本": "5.2" }},
        { id: 2, name: "智能手表", price: 599, category: "电子产品", description: "多功能智能手表，支持心率监测、血氧检测、运动追踪等功能。IP68防水，续航7天。", image: "../images/smartwatch.png", specs: { "品牌": "FitTime", "屏幕": "1.4英寸AMOLED", "防水": "IP68", "续航": "7天" }},
        { id: 3, name: "机械键盘", price: 399, category: "电脑配件", description: "Cherry轴机械键盘，RGB背光，全键无冲。铝合金外壳，手感极佳。", image: "../images/keyboard.png", specs: { "轴体": "Cherry红轴", "背光": "RGB", "连接": "USB-C", "重量": "850g" }},
        { id: 4, name: "USB-C 充电器", price: 89, category: "配件", description: "65W氮化镓充电器，支持PD快充协议，兼容笔记本、手机、平板。", image: "../images/charger.png", specs: { "功率": "65W", "接口": "USB-C", "技术": "氮化镓", "重量": "120g" }},
        { id: 5, name: "便携音箱", price: 199, category: "电子产品", description: "迷你蓝牙音箱，360度环绕立体声，IPX7防水，适合户外使用。", image: "../images/speaker.png", specs: { "品牌": "BoomBox", "续航": "12小时", "防水": "IPX7", "重量": "350g" }},
        { id: 6, name: "笔记本支架", price: 129, category: "办公配件", description: "铝合金笔记本支架，可调节高度角度，散热设计，保护颈椎。", image: "../images/laptop-stand.png", specs: { "材质": "铝合金", "承重": "10kg", "调节": "6档高度", "重量": "680g" }},
        { id: 7, name: "无线鼠标", price: 159, category: "电脑配件", description: "人体工学无线鼠标，静音点击，4000DPI可调，续航6个月。", image: "../images/mouse.png", specs: { "DPI": "4000", "连接": "2.4G无线", "续航": "6个月", "重量": "75g" }},
        { id: 8, name: "平板电脑", price: 1999, category: "电子产品", description: "10.9英寸全面屏平板，支持手写笔，适合学习和办公。", image: "../images/tablet.png", specs: { "屏幕": "10.9英寸", "存储": "128GB", "电池": "8000mAh", "重量": "450g" }},
        { id: 9, name: "运动水壶", price: 69, category: "运动户外", description: "1L大容量运动水壶，Tritan材质，防漏设计，刻度显示。", image: "../images/water-bottle.png", specs: { "容量": "1000ml", "材质": "Tritan", "特点": "防漏", "重量": "200g" }},
        { id: 10, name: "双肩背包", price: 259, category: "箱包", description: "商务休闲双肩包，15.6英寸电脑隔层，防水面料，多口袋设计。", image: "../images/backpack.png", specs: { "容量": "20L", "电脑层": "15.6英寸", "防水": "是", "重量": "650g" }},
        { id: 11, name: "护眼台灯", price: 179, category: "家居", description: "LED护眼台灯，无频闪，色温可调，适合学习和工作。", image: "../images/desk-lamp.png", specs: { "光源": "LED", "色温": "3000K-6000K", "功率": "12W", "重量": "800g" }},
        { id: 12, name: "保温杯", price: 99, category: "家居", description: "316不锈钢保温杯，500ml容量，12小时保温，便携设计。", image: "../images/thermos.png", specs: { "容量": "500ml", "材质": "316不锈钢", "保温": "12小时", "重量": "320g" }}
      ];
      localStorage.setItem('ecommerce_products', JSON.stringify(products));
    }
  },

  // 获取所有商品
  getAll() {
    return JSON.parse(localStorage.getItem('ecommerce_products') || '[]');
  },

  // 根据ID获取商品
  getById(id) {
    return this.getAll().find(p => p.id === parseInt(id));
  },

  // 搜索商品（模糊匹配名称、分类、描述）
  search(keyword) {
    const kw = keyword.toLowerCase();
    return this.getAll().filter(p => 
      p.name.toLowerCase().includes(kw) || 
      p.category.toLowerCase().includes(kw) ||
      p.description.toLowerCase().includes(kw)
    );
  }
};
