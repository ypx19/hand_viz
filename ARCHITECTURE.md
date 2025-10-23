# 系统架构文档

## 系统整体架构

```
┌─────────────────────────────────────────────────────────────────┐
│                     ROS 2 生态系统                              │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  其他 ROS 节点（RViz, 控制器等）                         │  │
│  │  订阅 /joint_states topic                               │  │
│  └──────────────────────────────────────────────────────────┘  │
│                           ↑                                      │
│                           │                                      │
│                    /joint_states                                 │
│              sensor_msgs/JointState                              │
│                           │                                      │
│                           ↓                                      │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │         JointStatePublisher ROS 2 Node                   │  │
│  │  (joint_state_publisher.py)                             │  │
│  │                                                          │  │
│  │  ┌──────────────────────────────────────────────────┐  │  │
│  │  │ 主线程 (ROS 事件循环)                            │  │  │
│  │  │ ✓ 处理 ROS 参数                                 │  │  │
│  │  │ ✓ 创建 Publisher                               │  │  │
│  │  │ ✓ 定时发布消息 (publish_joint_state)          │  │  │
│  │  └──────────────────────────────────────────────────┘  │  │
│  │                           ↑                             │  │
│  │                    Mutex Lock                           │  │
│  │                (线程安全同步)                          │  │
│  │                           ↓                             │  │
│  │  ┌──────────────────────────────────────────────────┐  │  │
│  │  │ 串口读取线程 (Serial Reader Thread)             │  │  │
│  │  │ ✓ 打开串口连接                                 │  │  │
│  │  │ ✓ 读取串口数据                                 │  │  │
│  │  │ ✓ 正则解析编码器位置                           │  │  │
│  │  │ ✓ 更新 joint_positions[]                      │  │  │
│  │  └──────────────────────────────────────────────────┘  │  │
│  └──────────────────────────────────────────────────────────┘  │
│                           ↑                                      │
│                    /dev/ttyACM0                                  │
│                  (串口通信 - 115200 baud)                       │
└─────────────────────────────────────────────────────────────────┘
                           ↑
                           │
┌─────────────────────────────────────────────────────────────────┐
│                    Arduino 硬件                                 │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  multi_rotary_encoder.ino                               │  │
│  │  ✓ 读取 5 个旋转编码器                                  │  │
│  │  ✓ 监听按钮按下                                        │  │
│  │  ✓ 控制 NeoPixel                                       │  │
│  │  ✓ 通过串口输出数据                                    │  │
│  │                                                          │  │
│  │  输出格式:                                              │  │
│  │  "Encoder #0 -> 123"                                   │  │
│  │  "Encoder #1 -> 456"                                   │  │
│  │  "Encoder #2 pressed"                                  │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                 │
│  硬件:                                                          │
│  ✓ Adafruit seesaw encoder                                     │
│  ✓ NeoPixel LED                                                │
│  ✓ 多个编码器通过 I2C 连接                                      │
└─────────────────────────────────────────────────────────────────┘
```

## 数据流详解

### 1. 初始化阶段

```python
JointStatePublisher.__init__()
    ├─ 声明和获取 ROS 参数
    │  ├─ port: 串口路径
    │  ├─ baudrate: 波特率
    │  ├─ publish_rate: 发布频率
    │  └─ num_joints: 关节数量
    │
    ├─ 初始化数据结构
    │  ├─ joint_positions: [0.0] * num_joints
    │  ├─ joint_names: ["joint_0", "joint_1", ...]
    │  └─ lock: threading.Lock()
    │
    ├─ 创建 ROS Publisher
    │  └─ /joint_states (sensor_msgs/JointState)
    │
    ├─ 创建定时器
    │  └─ 周期 = 1.0 / publish_rate
    │
    ├─ 连接串口
    │  └─ serial.Serial(port, baudrate, timeout=1.0)
    │
    └─ 启动串口读取线程
       └─ threading.Thread(target=read_serial_data, daemon=True)
```

### 2. 串口数据读取线程

```
read_serial_data() [运行在独立线程中]
    ├─ 打开并维持串口连接
    │
    └─ 循环读取数据:
       ├─ 检查串口是否有数据 (in_waiting)
       │
       ├─ 读取一行数据
       │
       ├─ 正则表达式匹配:
       │  │
       │  ├─ 模式 1: "Encoder #(\d+)\s*->\s*([-\d]+)"
       │  │  ├─ 匹配: "Encoder #0 -> 123"
       │  │  ├─ 提取: enc_id=0, position=123.0
       │  │  └─ 获取互斥锁 → 更新 joint_positions[0] = 123.0
       │  │
       │  └─ 模式 2: "Encoder #(\d+)\s+pressed"
       │     ├─ 匹配: "Encoder #2 pressed"
       │     └─ 记录日志
       │
       ├─ 异常处理
       │  ├─ UnicodeDecodeError: 记录警告
       │  └─ 其他异常: 记录错误
       │
       └─ 直到 self.running = False 时退出
```

### 3. 消息发布定时器

```
publish_joint_state() [由 ROS 定时器调用]
    ├─ 创建 JointState 消息
    │
    ├─ 填充消息内容:
    │  ├─ header.stamp: 当前时间戳
    │  ├─ header.frame_id: "world"
    │  ├─ name: ["joint_0", "joint_1", ..., "joint_4"]
    │  ├─ 获取互斥锁 → 复制 joint_positions[]
    │  ├─ position: [123.0, 456.0, 789.0, ...]
    │  ├─ velocity: [0.0, 0.0, ...]
    │  └─ effort: [0.0, 0.0, ...]
    │
    └─ 发布消息到 /joint_states
```

## 类设计

### JointStatePublisher

```python
class JointStatePublisher(Node):
    """
    ROS 2 节点，从 Arduino 串口读取编码器数据，发布 JointState 消息
    """
    
    # 属性
    serial_port: str            # 串口设备路径
    baudrate: int              # 波特率
    publish_rate: float        # 发布频率 (Hz)
    num_joints: int            # 关节数量
    
    joint_positions: List[float]   # 当前关节位置
    joint_names: List[str]         # 关节名称
    lock: threading.Lock       # 线程互斥锁
    
    ser: serial.Serial         # 串口对象
    serial_thread: threading.Thread  # 串口读取线程
    running: bool              # 运行标志
    
    publisher: Publisher       # JointState 发布器
    timer: Timer              # 定时发布定时器
    
    # 方法
    __init__()                 # 初始化节点
    connect_serial()           # 连接串口
    read_serial_data()         # 读取串口数据 (线程)
    publish_joint_state()      # 发布关节状态
    destroy_node()             # 清理资源
```

## 消息流程

```
时间轴示意:

Arduino 输出:
    ├─ [T0] "Encoder #0 -> 100"
    ├─ [T1] "Encoder #1 -> 200"  
    ├─ [T2] "Encoder #2 -> 300"
    ├─ [T3] "Encoder #3 -> 400"
    └─ [T4] "Encoder #4 -> 500"

串口读取线程 (read_serial_data):
    ├─ [T0+δ] 读到 "Encoder #0 -> 100"
    │        → 更新 joint_positions[0] = 100.0
    ├─ [T1+δ] 读到 "Encoder #1 -> 200"
    │        → 更新 joint_positions[1] = 200.0
    └─ ...

发布定时器 (每 1/50 = 20ms):
    ├─ [20ms]   发布 JointState
    │          {position: [100.0, 200.0, 300.0, ...]}
    ├─ [40ms]   发布 JointState
    ├─ [60ms]   发布 JointState
    │          {position: [100.0, 200.0, 300.0, 400.0, 500.0]}
    └─ ...
```

## 参数流

```
ROS 参数系统
    ↓
declare_parameter() 声明参数及默认值
    ↓
get_parameter() 获取参数值
    ↓
使用参数初始化
    │
    ├─ port → serial.Serial(port=...)
    ├─ baudrate → serial.Serial(baudrate=...)
    ├─ publish_rate → self.create_timer(1.0/publish_rate, ...)
    └─ num_joints → self.joint_positions = [0.0] * num_joints
```

## 线程安全模式

```
互斥锁 (Mutex) 保护 joint_positions:

读线程 (read_serial_data):
    ┌─────────────────────┐
    │ 获取互斥锁          │
    │ joint_positions[i] = value
    │ 释放互斥锁          │
    └─────────────────────┘
         ↕
    ┌─────────────────────┐
    │ 获取互斥锁          │
    │ copy(joint_positions)
    │ 释放互斥锁          │
    └─────────────────────┘
主线程 (publish_joint_state)

说明: 每次访问 joint_positions 都会获取和释放互斥锁，
      确保两个线程不会同时修改和读取数据。
```

## 错误处理流

```
异常处理层级:

Level 1: 串口连接异常
    ├─ SerialException 捕获
    ├─ 记录错误日志
    └─ 显示可用串口列表

Level 2: 数据读取异常
    ├─ UnicodeDecodeError 捕获
    ├─ 记录警告日志
    └─ 继续读取下一行

Level 3: 数据解析异常
    ├─ 正则匹配失败
    ├─ 编码器ID越界检查
    └─ 忽略无效数据

Level 4: 消息发布异常
    ├─ 异常捕获
    └─ 记录错误日志
```

## 清理和关闭

```
destroy_node()
    ├─ 设置 running = False (停止线程)
    ├─ 关闭串口连接
    │  └─ self.ser.close()
    ├─ 等待串口线程结束
    │  └─ thread.join(timeout=2.0)
    └─ 调用父类清理方法
       └─ super().destroy_node()

触发条件:
    ├─ Ctrl+C (KeyboardInterrupt)
    ├─ ROS 节点停止
    └─ 程序异常退出
```

---

这个架构设计确保了：
- ✅ **非阻塞**: 串口读取不会阻塞 ROS 消息发布
- ✅ **线程安全**: 使用互斥锁保护共享数据
- ✅ **稳健性**: 完善的错误处理和日志记录
- ✅ **灵活性**: 所有参数可配置，易于调整
- ✅ **可维护性**: 清晰的代码结构和注释
