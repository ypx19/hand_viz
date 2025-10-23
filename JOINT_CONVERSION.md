# 关节值转换说明

## 转换概述

本项目中，Arduino 编码器的原始值需要转换为标准的弧度值（-π 到 π）用于 ROS 2 的 `JointState` 消息。

## 转换公式

### 原始数据格式
- **来源**: Arduino 编码器的原始计数值
- **含义**: 每个单位代表编码器的一个"刻度"或"计数"
- **范围**: 取决于编码器的分辨率和转动方向

### 转换步骤

#### 步骤 1: 编码器刻度 → 度数（角度）
```
度数 = 原始值 × (360 / 24)
     = 原始值 × 15°
```

**说明**:
- 编码器每转一圈 = 360°
- 编码器的分辨率 = 24 刻度/圈
- 每个刻度 = 360° ÷ 24 = 15°

#### 步骤 2: 度数 → 弧度（弧度制）
```
弧度 = 度数 × (π / 180)
     = 度数 × 0.01745...
```

#### 步骤 3: 完整转换公式
```
弧度 = 原始值 × (360 / 24) × (π / 180)
     = 原始值 × (360π / 4320)
     = 原始值 × (π / 12)
```

### 最终代码实现

```python
import math

# 转换单个值
radian_value = encoder_tick * math.pi / 12.0

# 转换多个值
joint_positions_radians = [tick * math.pi / 12.0 for tick in raw_positions]
```

## 数值范围

### 输入范围（原始编码器值）
- 最小值: `-24` (向一个方向完整转一圈)
- 最大值: `+24` (向另一个方向完整转一圈)
- 中间值: `0` (初始位置/参考位置)

### 输出范围（弧度）
- 最小值: `-24 × π/12 = -2π ≈ -6.28`
- 最大值: `+24 × π/12 = +2π ≈ +6.28`
- **标准范围**: `-π 到 +π` (约 -3.14 到 +3.14)

### 范围限制

如果需要将输出限制在 `-π 到 +π` 范围内，可以使用 `atan2()` 函数：

```python
import math

def normalize_angle(angle):
    """将角度正规化到 -π 到 π 范围内"""
    return math.atan2(math.sin(angle), math.cos(angle))

# 使用
normalized_position = normalize_angle(raw_position * math.pi / 12.0)
```

## 验证转换

### 测试用例

| 原始值 | 度数 | 弧度 | 弧度值 |
|------|------|------|------|
| 0 | 0° | 0 | 0.000 |
| 1 | 15° | π/12 | 0.262 |
| 2 | 30° | π/6 | 0.524 |
| 4 | 60° | π/3 | 1.047 |
| 6 | 90° | π/2 | 1.571 |
| 12 | 180° | π | 3.142 |
| 24 | 360° | 2π | 6.283 |
| -12 | -180° | -π | -3.142 |
| -24 | -360° | -2π | -6.283 |

### Python 验证

```python
import math

def verify_conversion(raw_value):
    # 方法 1: 直接计算
    radian_direct = raw_value * math.pi / 12.0
    
    # 方法 2: 分步计算
    degrees = raw_value * (360 / 24)
    radian_step = degrees * (math.pi / 180)
    
    print(f"原始值: {raw_value}")
    print(f"  直接计算: {radian_direct:.4f}")
    print(f"  分步计算: {radian_step:.4f}")
    print(f"  相等: {abs(radian_direct - radian_step) < 1e-10}")
    print()

# 测试
for value in [0, 1, 6, 12, 24, -12]:
    verify_conversion(value)
```

输出示例：
```
原始值: 0
  直接计算: 0.0000
  分步计算: 0.0000
  相等: True

原始值: 6
  直接计算: 1.5708
  分步计算: 1.5708
  相等: True

原始值: 12
  直接计算: 3.1416
  分步计算: 3.1416
  相等: True
```

## 代码位置

### 转换在哪里执行

**文件**: `joint_state_publisher.py`  
**方法**: `publish_joint_state()`  
**行号**: ~151-152

```python
with self.lock:
    # Convert encoder positions to radians
    # Each tick = 360/24 = 15 degrees
    joint_state.position = [tick * math.pi / 12.0 for tick in self.joint_positions]
```

## 逆向转换

如果需要从弧度转回原始编码器值：

```python
def radian_to_encoder(radian_value):
    """从弧度转换回编码器值"""
    return int(radian_value * 12 / math.pi)

# 使用
original_tick = radian_to_encoder(1.571)  # 应该得到 6
```

## 常见问题

### Q: 为什么是 π/12？

**A**: 
```
编码器分辨率: 24 刻度/圈
每圈度数: 360°
每刻度度数: 360° / 24 = 15°
转弧度: 15° × (π/180°) = π/12
```

### Q: 如果需要不同的分辨率怎么办？

**A**: 修改转换因子。例如，如果是 32 刻度/圈：
```python
# 原: π/12
# 新: (360/32) * π/180 = 11.25° * π/180 = π/16

radian_value = encoder_tick * math.pi / 16.0
```

### Q: 需要限制在 [-π, π] 范围内吗？

**A**: 大多数情况不需要，因为输出自然在这个范围内。但如果需要，可以使用 `atan2()`：
```python
normalized = math.atan2(math.sin(angle), math.cos(angle))
```

### Q: 转换后的值可以直接用于控制吗？

**A**: 可以。大多数 ROS 2 控制器（如 `joint_trajectory_controller`）都接受弧度值。

## 参考资源

- [ROS 2 JointState 消息](http://docs.ros.org/en/humble/p/sensor_msgs/interfaces/msg/JointState.html)
- [Python math.pi 文档](https://docs.python.org/3/library/math.html)
- [弧度和度的转换](https://en.wikipedia.org/wiki/Radian)

---

**最后更新**: 2025-10-23  
**适用场景**: 24 刻度/圈的旋转编码器  
**输出格式**: 弧度（-π 到 π）  
**状态**: ✅ 已实现

