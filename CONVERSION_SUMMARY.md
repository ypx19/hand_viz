# 关节值转换快速参考

## 🎯 一句话总结

编码器的原始值 × **π/12** = 弧度值

## 📐 转换表格

| 编码器值 | → | 弧度值 | ≈ 度数 |
|---------|---|------|-------|
| 0 | → | 0 | 0° |
| 1 | → | π/12 ≈ 0.262 | 15° |
| 6 | → | π/2 ≈ 1.571 | 90° |
| 12 | → | π ≈ 3.142 | 180° |
| -6 | → | -π/2 ≈ -1.571 | -90° |
| -12 | → | -π ≈ -3.142 | -180° |

## 💻 代码

```python
import math

# 单个值转换
radian = encoder_value * math.pi / 12.0

# 列表转换
radians = [tick * math.pi / 12.0 for tick in encoder_values]
```

## 🔧 在代码中的位置

**文件**: `joint_state_publisher.py`  
**方法**: `publish_joint_state()`  
**代码**:
```python
joint_state.position = [tick * math.pi / 12.0 for tick in self.joint_positions]
```

## ✅ 验证

运行以下命令验证转换：

```bash
python3 -c "
import math
# 测试: 12 (180°) 应该转换为 π (3.14159...)
print(f'编码器值 12 = {12 * math.pi / 12.0:.4f} 弧度')
# 输出: 编码器值 12 = 3.1416 弧度 ✓
"
```

## 📖 详细文档

详见: [JOINT_CONVERSION.md](JOINT_CONVERSION.md)

---

**转换状态**: ✅ 已实现  
**输出范围**: -π 到 π (-3.14 到 3.14)  
**编码器分辨率**: 24 刻度/圈 (每刻度 15°)
