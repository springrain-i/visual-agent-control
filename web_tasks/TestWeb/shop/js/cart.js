// ==================== 购物车模块 ====================
const Cart = {
  // 获取购物车数据
  getItems() {
    return JSON.parse(localStorage.getItem('ecommerce_cart') || '[]');
  },

  // 保存购物车数据
  saveItems(items) {
    localStorage.setItem('ecommerce_cart', JSON.stringify(items));
    this.updateBadge();
  },

  // 添加商品到购物车
  add(productId, quantity = 1) {
    const items = this.getItems();
    const existing = items.find(item => item.productId === productId);
    
    if (existing) {
      existing.quantity += quantity;
    } else {
      items.push({ productId, quantity });
    }
    
    this.saveItems(items);
    showToast('已加入购物车', 'success');
  },

  // 更新商品数量
  updateQuantity(productId, quantity) {
    const items = this.getItems();
    const item = items.find(i => i.productId === productId);

    if (item) {
      if (quantity <= 0) {
        this.remove(productId);
      } else {
        item.quantity = quantity;
        this.saveItems(items);
        showToast(`数量已更新为 ${quantity}`, 'success');
      }
    }
  },

  // 删除商品
  remove(productId) {
    const items = this.getItems().filter(i => i.productId !== productId);
    this.saveItems(items);
    showToast('已从购物车移除', 'success');
  },

  // 清空购物车
  clear() {
    this.saveItems([]);
  },

  // 计算总价
  getTotal() {
    const items = this.getItems();
    const products = DB.getAll();
    
    return items.reduce((sum, item) => {
      const product = products.find(p => p.id === item.productId);
      return sum + (product ? product.price * item.quantity : 0);
    }, 0);
  },

  // 获取商品总数
  getItemCount() {
    return this.getItems().reduce((sum, item) => sum + item.quantity, 0);
  },

  // 更新徽章
  updateBadge() {
    const badge = document.getElementById('cartBadge');
    if (badge) {
      const count = this.getItemCount();
      badge.textContent = count;
      badge.classList.toggle('has-items', count > 0);
    }
  }
};
