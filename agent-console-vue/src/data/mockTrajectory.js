const basePath = "/trajectory/testweb_shop_usb_add_cart";

export const defaultTask = "打开商城，搜索 USB，进入商品详情页，并把商品加入购物车。";

export const actionLabels = {
  open_url: "打开",
  left_click: "点击",
  type: "输入",
  key: "按键",
  scroll: "滚动",
  wait: "等待",
  terminate: "终止",
};

export const mockSteps = [
  {
    action: "open_url",
    image: `${basePath}/step_000_visual.png`,
    url: "about:blank -> TestWeb",
    think: "The browser is blank, so I should open the TestWeb workbench first.",
    tool: {
      name: "computer_use",
      arguments: {
        action: "open_url",
        url: "file:///D:/Code/NLP/final/web_tasks/TestWeb/index.html",
      },
    },
    history: [],
  },
  {
    action: "left_click",
    image: `${basePath}/step_001_visual.png`,
    url: "file:///.../TestWeb/index.html",
    think: "The workbench shows the ecommerce shop card. I should enter the shop module.",
    tool: {
      name: "computer_use",
      arguments: { action: "left_click", coordinate: [246, 580] },
    },
    history: ["open_url TestWeb workbench"],
  },
  {
    action: "left_click",
    image: `${basePath}/step_002_visual.png`,
    url: "file:///.../TestWeb/shop/index.html",
    think: "The shop homepage is open and the search box is visible in the navbar. I should focus it.",
    tool: {
      name: "computer_use",
      arguments: { action: "left_click", coordinate: [561, 42] },
    },
    history: ["open_url TestWeb workbench", "left_click [246, 580]"],
  },
  {
    action: "type",
    image: `${basePath}/step_003_visual.png`,
    url: "file:///.../TestWeb/shop/index.html",
    think: "The search input is focused. I should type the product keyword USB.",
    tool: {
      name: "computer_use",
      arguments: { action: "type", text: "USB" },
    },
    history: ["open_url TestWeb workbench", "left_click [246, 580]", "left_click [561, 42]"],
  },
  {
    action: "key",
    image: `${basePath}/step_004_visual.png`,
    url: "file:///.../TestWeb/shop/index.html?q=USB",
    think: "The keyword has been entered. I should press Enter to submit the search.",
    tool: {
      name: "computer_use",
      arguments: { action: "key", keys: ["Enter"] },
    },
    history: [
      "open_url TestWeb workbench",
      "left_click [246, 580]",
      "left_click [561, 42]",
      'type "USB"',
    ],
  },
  {
    action: "left_click",
    image: `${basePath}/step_005_visual.png`,
    url: "file:///.../TestWeb/shop/search.html?q=USB",
    think: "The search result page shows one matching product. I should click the view details button.",
    tool: {
      name: "computer_use",
      arguments: { action: "left_click", coordinate: [157, 703] },
    },
    history: [
      "open_url TestWeb workbench",
      "left_click [246, 580]",
      "left_click [561, 42]",
      'type "USB"',
      "key Enter",
    ],
  },
  {
    action: "left_click",
    image: `${basePath}/step_006_visual.png`,
    url: "file:///.../TestWeb/shop/pages/product.html?id=4",
    think: "The USB-C charger detail page is open. I should click Add to Cart.",
    tool: {
      name: "computer_use",
      arguments: { action: "left_click", coordinate: [722, 736] },
    },
    history: [
      "open_url TestWeb workbench",
      "left_click [246, 580]",
      "left_click [561, 42]",
      'type "USB"',
      "key Enter",
      "left_click [157, 703]",
    ],
  },
  {
    action: "terminate",
    image: `${basePath}/step_007_visual.png`,
    url: "file:///.../TestWeb/shop/pages/product.html?id=4",
    think: "The cart badge shows one item, so the task is complete.",
    tool: {
      name: "computer_use",
      arguments: { action: "terminate", status: "success" },
    },
    history: [
      "open_url TestWeb workbench",
      "left_click [246, 580]",
      "left_click [561, 42]",
      'type "USB"',
      "key Enter",
      "left_click [157, 703]",
      "left_click [722, 736]",
    ],
  },
];
