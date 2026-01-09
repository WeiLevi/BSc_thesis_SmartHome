from typing import Any, Text, Dict, List
from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher
from rasa_sdk.events import SlotSet
import logging
import requests

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("action_debug.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Home Assistant配置
HA_URL = "http://localhost:8123"
HA_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiIxNjJmYTYzZDRkZGM0Y2QwOThjOTZmNGVhOWNmYTIzNCIsImlhdCI6MTc0MzYxNzU4MCwiZXhwIjoyMDU4OTc3NTgwfQ.xVLpk5dxDbwkVyFlfK4NmZSAC5CDbIB8C9pFcvM1qEU"
HA_HEADERS = {
    "Authorization": f"Bearer {HA_TOKEN}",
    "Content-Type": "application/json",
}

# 设备映射字典
DEVICE_MAPPINGS = {
    "light": "input_boolean",
    "ac": "input_boolean",
    "air conditioner": "input_boolean",
    "curtain": "input_number"
}

# 房间映射字典
ROOM_MAPPINGS = {
    "living room": "living_room",
    "bedroom": "bedroom",
    "kitchen": "kitchen",
    "child room": "child_room",
    "bathroom": "bathroom",
    "office": "office",
    "dining room": "dining_room"
}

# 设备属性后缀映射
DEVICE_SUFFIX = {
    "light": "light_power",
    "ac": "ac_power",
    "air conditioner": "ac_power",
    "curtain": "curtain_position"
}

class ActionSetCommandType(Action):
    """设置命令类型槽位"""

    def name(self) -> Text:
        return "action_set_command_type"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:

        # 获取当前意图
        intent = tracker.latest_message.get('intent', {}).get('name')
        logger.info(f"Execute Set Command Type Action - Intention: {intent}")

        # 根据意图设置命令类型
        # 原有代码部分
        if intent == "turn_on" or intent == "open_curtains_fully":
            logger.info("Set the command type to: turn_on")
            return [SlotSet("command_type", "turn_on")]
        elif intent == "turn_off" or intent == "close_curtains_fully":
            logger.info("Set the command type to: turn_off")
            return [SlotSet("command_type", "turn_off")]
        elif intent == "set_curtains_percentage_specific":
            logger.info("Set the command type to: set_percentage")
            return [SlotSet("command_type", "set_percentage")]
        elif intent == "adjust_curtains_vague_increase":
            logger.info("Set the command type to: increase")
            return [SlotSet("command_type", "increase")]
        elif intent == "adjust_curtains_vague_decrease":
            logger.info("Set the command type to: decrease")
            return [SlotSet("command_type", "decrease")]

        # 空调控制命令类型
        elif intent == "set_ac_temperature":
            logger.info("Set the command type to: set_temperature")
            return [SlotSet("command_type", "set_temperature")]
        elif intent == "increase_ac_temperature_vague":
            logger.info("Set the command type to: increase_vague")
            return [SlotSet("command_type", "increase_vague")]
        elif intent == "decrease_ac_temperature_vague":
            logger.info("Set the command type to: decrease_vague")
            return [SlotSet("command_type", "decrease_vague")]
        elif intent == "increase_ac_temperature_specific":
            logger.info("Set the command type to: increase_specific")
            return [SlotSet("command_type", "increase_specific")]
        elif intent == "decrease_ac_temperature_specific":
            logger.info("Set the command type to: decrease_specific")
            return [SlotSet("command_type", "decrease_specific")]
        elif intent == "set_ac_fan_speed":
            logger.info("Set the command type to: set_fan_speed")
            return [SlotSet("command_type", "set_fan_speed")]
        elif intent == "increase_ac_fan_speed":
            logger.info("Set the command type to: increase_fan_speed")
            return [SlotSet("command_type", "increase_fan_speed")]
        elif intent == "decrease_ac_fan_speed":
            logger.info("Set the command type to: decrease_fan_speed")
            return [SlotSet("command_type", "decrease_fan_speed")]
        elif intent == "set_ac_mode":
            logger.info("Set the command type to: set_ac_mode")
            return [SlotSet("command_type", "set_ac_mode")]

        # 灯光控制命令类型
        elif intent == "increase_light":
            logger.info("Set the command type to: increase_light")
            return [SlotSet("command_type", "increase_light")]
        elif intent == "dim_lights":
            logger.info("Set the command type to: dim_lights")
            return [SlotSet("command_type", "dim_lights")]
        elif intent == "set_light_to_value":
            logger.info("Set the command type to: set_light_to_value")
            return [SlotSet("command_type", "set_light_to_value")]

        logger.warning(f"Unknown intent: {intent}, command type not set")
        return []


class ActionCheckMissingInfo(Action):
    """基于意图检查缺失的信息并询问用户"""

    def name(self) -> Text:
        return "action_check_missing_info"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:

        events = []

        # 获取当前意图
        intent = tracker.latest_message.get('intent', {}).get('name')
        logger.info(f"Execute the check missing information action - intent: {intent}")

        # 获取当前的命令类型(如果存在)
        command_type = tracker.get_slot('command_type')
        awaiting_info = tracker.get_slot('awaiting_info')

        logger.info(f"Current command type: {command_type}, Waiting for information status: {awaiting_info}")

        # 窗帘相关意图的自动处理
        curtain_intents = [
            "set_curtains_percentage_specific",
            "adjust_curtains_vague_increase",
            "adjust_curtains_vague_decrease",
            "open_curtains_fully",
            "close_curtains_fully"
        ]

        if intent in curtain_intents:
            logger.info(f"Curtain related intent detected: {intent}，Automatically set device to curtain")
            events.append(SlotSet('device', 'curtain'))

        # 获取当前意图所需的槽位
        # 如果是inform意图并且有正在等待的命令，使用命令类型来确定所需槽位
        if intent == "inform" and command_type and awaiting_info:
            # 使用命令类型来确定所需槽位
            required_slots = self._get_required_slots_for_command_type(command_type)
            logger.info(f"Inform intent, using command type '{command_type}' required slots: {required_slots}")
        else:
            # 否则使用意图来确定所需槽位
            required_slots = self._get_required_slots_for_intent(intent)
            logger.info(f"intent '{intent}' required slots: {required_slots}")

        # 从最新消息中获取实体
        entities = tracker.latest_message.get('entities', [])
        logger.info(f"Extracted Entities: {entities}")

        # 获取当前槽位值
        current_slots = {}
        for slot in required_slots:
            # 获取当前槽位值
            current_value = tracker.get_slot(slot)
            current_slots[slot] = current_value
            logger.info(f"Current Slot {slot}: {current_value}")

        # 处理device类型和实体
        device_entity = None
        device_type = None

        # 从实体中更新槽位
        for entity in entities:
            entity_type = entity.get('entity')
            entity_value = entity.get('value')

            # 对于窗帘相关意图，跳过device实体处理(因为已自动设置)
            if intent in curtain_intents and entity_type == 'device':
                continue

            # 处理device实体及其类型
            if entity_type == 'device':
                device_entity = entity
                device_value = entity_value.lower()
                # 检查是否有type附加信息
                entity_data = entity.get("additional_info", {})
                device_type = entity_data.get("type") if entity_data else None

                # 只有在当前槽位要求device时才设置
                if 'device' in required_slots:
                    current_slots['device'] = device_value
                    events.append(SlotSet('device', device_value))
                    logger.info(f"Update device slots: {device_value}, type: {device_type}")

            # 处理其他实体
            elif entity_type in required_slots:
                current_slots[entity_type] = entity_value.lower()
                events.append(SlotSet(entity_type, entity_value.lower()))
                logger.info(f"Update device slots {entity_type}: {entity_value.lower()}")

        # 特殊处理inform意图 - 尝试从文本中提取信息
        if intent == "inform" and tracker.latest_message.get('text'):
            text = tracker.latest_message.get('text').lower()
            logger.info(f"Processing inform intent text: '{text}'")

            # 如果当前没有设备，尝试从文本中识别
            if 'device' in required_slots and not current_slots.get('device'):
                for device in DEVICE_MAPPINGS:
                    if device in text:
                        current_slots['device'] = device
                        events.append(SlotSet('device', device))
                        logger.info(f"Extracting devices from text: {device}")

                        # 如果识别到的是curtain相关的词，设置device_type
                        if device == "curtain" or "curtain" in device:
                            device_type = "curtain"
                        break

            # 如果当前没有房间，尝试从文本中识别
            if 'room' in required_slots and not current_slots.get('room'):
                for room in ROOM_MAPPINGS:
                    if room in text:
                        current_slots['room'] = room
                        events.append(SlotSet('room', room))
                        logger.info(f"Extracting room from text: {room}")
                        break

            # 如果当前没有亮度，尝试从文本中识别
            if 'brightness' in required_slots and not current_slots.get('brightness'):
                # 检查文本中是否包含亮度相关的词
                brightness_patterns = ["0", "25", "50", "75", "100", "full", "half", "quarter", "minimum", "maximum"]
                for pattern in brightness_patterns:
                    if pattern in text:
                        current_slots['brightness'] = pattern
                        events.append(SlotSet('brightness', pattern))
                        logger.info(f"Extracting brightness from text: {pattern}")
                        break

        # 验证槽位值
        for slot, value in list(current_slots.items()):
            if not self._validate_slot(slot, value, intent, device_type):
                logger.warning(f"The '{value}' in '{slot}' invalid")

                if slot == 'device':
                    dispatcher.utter_message(text=f"Sorry, I don't support controlling this {value}.")
                elif slot == 'room':
                    dispatcher.utter_message(text=f"Sorry, I don't recognize the room '{value}'.")
                else:
                    dispatcher.utter_message(text=f"Sorry, the {slot} value '{value}' is not valid.")

                events.append(SlotSet(slot, None))
                current_slots[slot] = None

        # 查找第一个缺失的槽位
        missing_slot = None
        for slot in required_slots:
            if not current_slots.get(slot):
                missing_slot = slot
                break

        # 如果有缺失的槽位，询问用户
        if missing_slot:
            logger.info(f"Missing Slots: {missing_slot}, Send an inquiry")
            if missing_slot == 'device':
                dispatcher.utter_message(response="utter_ask_device")
            elif missing_slot == 'room':
                dispatcher.utter_message(response="utter_ask_room")
            elif missing_slot == 'percentage':
                dispatcher.utter_message(response="utter_ask_percentage")
            elif missing_slot == 'brightness':
                dispatcher.utter_message(response="utter_ask_brightness")
            else:
                dispatcher.utter_message(text=f"Please tell me what {missing_slot} you want?")

            events.append(SlotSet('awaiting_info', True))
            return events

        # 所有信息齐全，清除等待标志
        logger.info("All necessary information complete")
        events.append(SlotSet('awaiting_info', False))
        return events

    def _get_required_slots_for_command_type(self, command_type):
        """基于命令类型返回所需的槽位列表"""
        command_slots_mapping = {
            "set_light_to_value": ['room', 'device', 'brightness'],
            "turn_on": ['device', 'room'],
            "turn_off": ['device', 'room'],
            "set_percentage": ['room', 'percentage'],
            "increase": ['room'],
            "decrease": ['room'],
            # 空调温度控制
            "set_temperature": ['room', 'temperature_value'],
            "increase_vague": ['room'],
            "decrease_vague": ['room'],
            "increase_specific": ['room', 'temperature_change_value'],
            "decrease_specific": ['room', 'temperature_change_value'],
            # 空调风速控制
            "set_fan_speed": ['room', 'fan_speed'],
            "increase_fan_speed": ['room'],
            "decrease_fan_speed": ['room'],
            # 空调模式控制
            "set_ac_mode": ['room', 'ac_mode'],
            # 灯光控制
            "increase_light": ['room', 'device'],
            "dim_lights": ['room', 'device'],
        }

        return command_slots_mapping.get(command_type, [])

    def _get_required_slots_for_intent(self, intent):
        """基于意图返回所需的槽位列表"""
        # 窗帘相关意图的特殊处理
        curtain_intents = {
            "set_curtains_percentage_specific": ["room", "percentage"],  # 不需要device
            "adjust_curtains_vague_increase": ["room"],
            "adjust_curtains_vague_decrease": ["room"],
            "open_curtains_fully": ["room"],
            "close_curtains_fully": ["room"]
        }

        # 空调相关意图的特殊处理
        ac_intents = {
            "set_ac_temperature": ["room", "temperature_value"],
            "increase_ac_temperature_vague": ["room"],
            "decrease_ac_temperature_vague": ["room"],
            "increase_ac_temperature_specific": ["room", "temperature_change_value"],
            "decrease_ac_temperature_specific": ["room", "temperature_change_value"],
            "set_ac_fan_speed": ["room", "fan_speed"],
            "increase_ac_fan_speed": ["room"],
            "decrease_ac_fan_speed": ["room"],
            "set_ac_mode": ["room", "ac_mode"]
        }

        # 灯光控制意图的特殊处理
        light_intents = {
            "increase_light": ["room", "device"],
            "dim_lights": ["room", "device"],
            "set_light_to_value": ["room", "device", "brightness"]
        }

        # 如果是窗帘相关意图，使用特定槽位列表
        if intent in curtain_intents:
            return curtain_intents[intent]

        # 如果是空调相关意图，使用特定槽位列表
        if intent in ac_intents:
            return ac_intents[intent]

        # 如果是灯光控制意图，使用特定槽位列表
        if intent in light_intents:
            return light_intents[intent]

        # 其他意图的标准槽位
        intent_slot_mapping = {
            "turn_on": ["device", "room"],
            "turn_off": ["device", "room"],
            # inform意图返回空列表，因为我们会根据当前状态来确定所需槽位
            "inform": [],
            # 可以根据需要添加更多意图和槽位组合
        }

        return intent_slot_mapping.get(intent, [])

    def _validate_slot(self, slot, value, intent, device_type=None):
        """验证槽位值是否有效"""
        if value is None:
            return False

        # 设备槽位验证
        if slot == 'device':
            # 基本验证：设备是否在映射列表中
            if value not in DEVICE_MAPPINGS:
                return False

            # 针对窗帘百分比设置的特殊验证
            if intent == "set_curtains_percentage_specific":
                # 检查设备类型是否为窗帘
                return device_type == "curtain" or value == "curtain"

            return True

        # 房间槽位验证
        if slot == 'room':
            return value in ROOM_MAPPINGS

        # 百分比槽位验证
        if slot == 'percentage':
            # 处理文字百分比
            if value in ["quarter", "half", "three-quarters"]:
                return True

            # 处理数字百分比
            try:
                percent = float(value)
                return 0 <= percent <= 100
            except (ValueError, TypeError):
                return False

        # 亮度槽位验证
        if slot == 'brightness':
            # 处理同义词转换后的百分比
            valid_values = ["0", "25", "50", "75", "100"]
            if value in valid_values:
                return True

            # 尝试转换成数字
            try:
                percent = float(value)
                return percent in [0, 25, 50, 75, 100]
            except (ValueError, TypeError):
                return False

        # 温度值验证
        if slot == 'temperature_value':
            try:
                temp = float(value)
                return 16 <= temp <= 30  # 温度有效范围
            except (ValueError, TypeError):
                return False

        # 温度变化值验证
        if slot == 'temperature_change_value':
            try:
                change = float(value)
                return 1 <= change <= 10  # 变化幅度有效范围
            except (ValueError, TypeError):
                return False

        # 风速验证
        if slot == 'fan_speed':
            return value.lower() in ["low", "medium", "high"]

        # 空调模式验证
        if slot == 'ac_mode':
            valid_modes = ["cool", "heat", "dry", "auto", "cooling", "heating",
                           "dehumidify", "automatic", "cold", "warm", "drying"]
            return value.lower() in valid_modes

        return True


class ActionControlDevice(Action):
    """控制设备的核心动作"""

    def name(self) -> Text:
        return "action_control_device"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:

        # 获取当前槽位值
        current_device = tracker.get_slot('device')
        current_room = tracker.get_slot('room')
        command_type = tracker.get_slot('command_type')
        awaiting_info = tracker.get_slot('awaiting_info')

        # 温度控制相关槽位
        temperature_value = tracker.get_slot('temperature_value')
        temperature_change_value = tracker.get_slot('temperature_change_value')

        # 风速控制相关槽位
        fan_speed = tracker.get_slot('fan_speed')

        # 空调模式相关槽位
        ac_mode = tracker.get_slot('ac_mode')

        # 亮度相关槽位
        brightness = tracker.get_slot('brightness')

        # 针对特定命令类型获取额外槽位
        percentage = None
        if command_type == "set_percentage":
            percentage = tracker.get_slot('percentage')
            logger.info(f"Percentage Slot Value: {percentage}")

            # 处理文字百分比转换为数值
            if percentage == "quarter":
                percentage = 25
            elif percentage == "half":
                percentage = 50
            elif percentage == "three-quarters":
                percentage = 75

        logger.info(
            f"Execute device control - device: {current_device}, room: {current_room}, command type: {command_type}, Waiting for information: {awaiting_info}")

        # 如果正在等待信息，跳过执行
        if awaiting_info:
            logger.info("Waiting for more information from the user, no control is being executed yet")
            return []

        # 空调温度控制命令
        if command_type in ["set_temperature", "increase_vague", "decrease_vague",
                            "increase_specific", "decrease_specific"]:
            if not current_room:
                logger.warning("The room information is incomplete and the air conditioning temperature control cannot be performed")
                return []

            # 特定温度设置需要温度值
            if command_type == "set_temperature" and temperature_value is None:
                logger.warning("Set temperature command missing temperature value")
                return []

            # 特定增减温度需要温度变化值
            if command_type in ["increase_specific", "decrease_specific"] and temperature_change_value is None:
                logger.warning(f"{command_type}The command is missing the temperature change value")
                return []

            return self._control_ac_temperature(
                dispatcher,
                command_type,
                current_room,
                temperature_value,
                temperature_change_value
            )

        # 风速控制命令
        elif command_type in ["set_fan_speed", "increase_fan_speed", "decrease_fan_speed"]:
            if not current_room:
                logger.warning("The room information is incomplete and wind speed control cannot be performed.")
                return []

            # 特定风速设置需要风速值
            if command_type == "set_fan_speed" and fan_speed is None:
                logger.warning("Set wind speed command is missing wind speed value")
                return []

            return self._control_ac_fan_speed(dispatcher, command_type, current_room, fan_speed)

        # 模式控制命令
        elif command_type == "set_ac_mode":
            if not current_room or not ac_mode:
                logger.warning("The room or mode information is incomplete and mode control cannot be performed.")
                return []

            return self._control_ac_mode(dispatcher, current_room, ac_mode)

        # 灯光亮度控制命令
        elif command_type in ["increase_light", "dim_lights", "set_light_to_value"]:
            if not current_room or not current_device:
                logger.warning("The room or device information is incomplete and lighting control cannot be performed.")
                return []

            # 验证设备是否为灯光类设备
            light_devices = ["light", "lamp", "lighting", "chandelier", "sconces"]
            if current_device not in light_devices and not any(d in current_device for d in light_devices):
                logger.warning(f"Device '{current_device}' is not a lighting device and cannot perform brightness control.")
                dispatcher.utter_message(text=f"Sorry, I can only adjust brightness for light devices.")
                return []

            # 特定亮度设置需要亮度值
            if command_type == "set_light_to_value" and brightness is None:
                logger.warning("Set brightness command missing brightness value")
                return []

            if command_type == "increase_light":
                return self._increase_light_brightness(dispatcher, current_device, current_room)
            elif command_type == "dim_lights":
                return self._decrease_light_brightness(dispatcher, current_device, current_room)
            elif command_type == "set_light_to_value":
                return self._set_light_brightness(dispatcher, current_device, current_room, brightness)

        # 确保所有信息齐全
        if not current_device or not current_room or not command_type:
            logger.warning("The information is incomplete and the device control cannot be performed")
            return []

        # 对于特定命令，检查额外所需槽位
        if command_type == "set_percentage" and percentage is None:
            logger.warning("Set percent command missing percent value")
            return []

        # 执行设备控制
        if command_type in ["turn_on", "turn_off"]:
            return self._control_device(dispatcher, command_type, current_device, current_room)
        elif command_type == "set_percentage":
            return self._set_curtain_percentage(dispatcher, current_device, current_room, percentage)
        elif command_type in ["increase", "decrease"] and current_device == "curtain":
            return self._adjust_curtain_percentage(dispatcher, command_type, current_room)

        logger.warning(f"Unsupported command type: {command_type}")
        return []

    def _control_device(self, dispatcher, command_type, device, room):
        """执行实际的设备控制"""
        # 映射到Home Assistant实体
        ha_device_type = DEVICE_MAPPINGS.get(device)
        ha_room = ROOM_MAPPINGS.get(room)
        ha_device_suffix = DEVICE_SUFFIX.get(device)

        # 构建实体ID
        entity_id = f"{ha_device_type}.{ha_room}_{ha_device_suffix}"
        logger.info(f"Constructed entity ID: {entity_id}")

        # 确定服务和附加数据
        service = None
        additional_data = {}

        if ha_device_type == "input_boolean":
            service = f"input_boolean/{command_type}"
        elif ha_device_type == "input_number" and device == "curtain":
            service = "input_number/set_value"
            if command_type == "turn_on":
                additional_data = {"value": 100}  # 完全打开
            else:
                additional_data = {"value": 0}  # 完全关闭

        if not service:
            logger.error(f"Unsupported device type: {ha_device_type}")
            dispatcher.utter_message(text=f"Sorry, I don't know how to {command_type} the {device}.")
            return []

        # 准备请求数据
        data = {"entity_id": entity_id}
        data.update(additional_data)

        logger.info(f"Sending a request to Home Assistant - service: {service}, data: {data}")

        try:
            # 发送请求到Home Assistant
            response = requests.post(
                f"{HA_URL}/api/services/{service}",
                headers=HA_HEADERS,
                json=data
            )

            logger.info(f"Response status code: {response.status_code}")

            # 检查响应
            if response.status_code == 200:
                # 灯光设备的特殊处理 - 同步亮度值
                if device == "light" or any(
                        light_word in device for light_word in ["lamp", "lighting", "chandelier", "sconces"]):
                    brightness_entity_id = f"input_number.{ha_room}_light_brightness"

                    if command_type == "turn_on":
                        # 开灯时将亮度设为100%
                        brightness_data = {
                            "entity_id": brightness_entity_id,
                            "value": 100
                        }
                        brightness_response = requests.post(
                            f"{HA_URL}/api/services/input_number/set_value",
                            headers=HA_HEADERS,
                            json=brightness_data
                        )
                        logger.info(f"Light on - Set brightness to 100%: {brightness_response.status_code}")

                    elif command_type == "turn_off":
                        # 关灯时将亮度设为0%
                        brightness_data = {
                            "entity_id": brightness_entity_id,
                            "value": 0
                        }
                        brightness_response = requests.post(
                            f"{HA_URL}/api/services/input_number/set_value",
                            headers=HA_HEADERS,
                            json=brightness_data
                        )
                        logger.info(f"Lights off - Set brightness to 0%: {brightness_response.status_code}")

                # 根据设备和命令类型选择回复
                if device == "curtain":
                    if command_type == "turn_on":
                        dispatcher.utter_message(text=f"I've completely opened the curtains in the {room}.")
                    else:  # turn_off
                        dispatcher.utter_message(text=f"I've completely closed the curtains in the {room}.")
                else:
                    action_text = "turned on" if command_type == "turn_on" else "turned off"
                    dispatcher.utter_message(text=f"I've {action_text} the {device} in the {room}.")

                # 控制成功后清除所有槽位
                return [SlotSet('command_type', None), SlotSet('device', None),
                        SlotSet('room', None), SlotSet('awaiting_info', None)]
            else:
                logger.error(f"Control device failed: {response.status_code}, {response.text}")
                dispatcher.utter_message(
                    text=f"Sorry, I couldn't control the {device} in the {room}. Error: {response.status_code}")

        except Exception as e:
            logger.exception(f"Error when calling Home Assistant API: {str(e)}")
            dispatcher.utter_message(text=f"Sorry, there was an error controlling the device: {str(e)}")

        # 如果执行失败，也清除命令类型
        return [SlotSet('command_type', None)]

    def _set_curtain_percentage(self, dispatcher, device, room, percentage):
        """设置窗帘百分比"""
        # 验证设备是否为窗帘
        if device != "curtain":
            logger.error(f"Device '{device}' is not a curtain, the percentage cannot be set")
            dispatcher.utter_message(text=f"Sorry, I can only set percentages for curtains.")
            return []

        # 确保百分比是有效值
        try:
            percentage_value = int(percentage)
        except (ValueError, TypeError):
            logger.error(f"Invalid percentage value: {percentage}")
            dispatcher.utter_message(text=f"Sorry, I need a valid percentage value for curtains.")
            return []

        # 映射到Home Assistant实体
        ha_device_type = DEVICE_MAPPINGS.get("curtain")  # 应该是 "input_number"
        ha_room = ROOM_MAPPINGS.get(room)
        ha_device_suffix = DEVICE_SUFFIX.get("curtain")  # 窗帘位置的后缀

        # 构建实体ID
        entity_id = f"{ha_device_type}.{ha_room}_{ha_device_suffix}"
        logger.info(f"Constructed entity ID: {entity_id}")

        # 准备服务和数据
        service = "input_number/set_value"
        data = {
            "entity_id": entity_id,
            "value": percentage_value
        }

        logger.info(f"Sending a request to Home Assistant - service: {service}, data: {data}")

        try:
            # 发送请求到Home Assistant
            response = requests.post(
                f"{HA_URL}/api/services/{service}",
                headers=HA_HEADERS,
                json=data
            )

            logger.info(f"Response status code: {response.status_code}")

            # 检查响应
            if response.status_code == 200:
                dispatcher.utter_message(text=f"I've set the curtains in the {room} to {percentage_value}% open.")
                # 控制成功后清除所有槽位
                return [SlotSet('command_type', None), SlotSet('device', None),
                        SlotSet('room', None), SlotSet('percentage', None),
                        SlotSet('awaiting_info', None)]
            else:
                logger.error(f"Failed to set curtain percentage: {response.status_code}, {response.text}")
                dispatcher.utter_message(
                    text=f"Sorry, I couldn't set the curtains in the {room} to {percentage_value}%. Error: {response.status_code}")

        except Exception as e:
            logger.exception(f"Error when calling Home Assistant API: {str(e)}")
            dispatcher.utter_message(text=f"Sorry, there was an error setting the curtains: {str(e)}")

        # 如果执行失败，也清除命令类型
        return [SlotSet('command_type', None)]

    def _adjust_curtain_percentage(self, dispatcher, command_type, room):
        """增量调整窗帘开合度"""
        # 映射到Home Assistant实体
        ha_device_type = DEVICE_MAPPINGS.get("curtain")  # 应该是 "input_number"
        ha_room = ROOM_MAPPINGS.get(room)
        ha_device_suffix = DEVICE_SUFFIX.get("curtain")  # 窗帘位置的后缀

        # 构建实体ID
        entity_id = f"{ha_device_type}.{ha_room}_{ha_device_suffix}"
        logger.info(f"Constructed entity ID: {entity_id}")

        # 先获取当前窗帘位置
        try:
            current_state_response = requests.get(
                f"{HA_URL}/api/states/{entity_id}",
                headers=HA_HEADERS
            )

            if current_state_response.status_code != 200:
                logger.error(f"Failed to obtain the current status of the curtain: {current_state_response.status_code}")
                dispatcher.utter_message(text=f"Sorry, I couldn't determine the current position of the curtains.")
                return [SlotSet('command_type', None)]

            current_state = current_state_response.json()
            try:
                current_value = float(current_state.get("state", 50))
            except (ValueError, TypeError):
                logger.error(f"Invalid current curtain position value: {current_state.get('state')}")
                current_value = 50  # 默认值

            # 调整幅度
            adjustment = 25  # 25%的调整幅度

            # 根据命令调整值
            if command_type == "increase":
                # 增加开度，但不超过100%
                new_value = min(100, current_value + adjustment)
                action_text = "opened"
            else:  # decrease
                # 减少开度，但不低于0%
                new_value = max(0, current_value - adjustment)
                action_text = "closed"

            logger.info(f"Curtain adjustment: current value {current_value}%, new value {new_value}%")

            # 如果没有实际变化，通知用户
            if new_value == current_value:
                if command_type == "increase":
                    dispatcher.utter_message(text=f"The curtains in the {room} are already fully open.")
                else:
                    dispatcher.utter_message(text=f"The curtains in the {room} are already fully closed.")
                return [SlotSet('command_type', None)]

            # 发送调整请求
            service = "input_number/set_value"
            data = {
                "entity_id": entity_id,
                "value": new_value
            }

            logger.info(f"Sending requests to Home Assistant - Services: {service}, data: {data}")

            response = requests.post(
                f"{HA_URL}/api/services/{service}",
                headers=HA_HEADERS,
                json=data
            )

            if response.status_code == 200:
                dispatcher.utter_message(text=f"I've {action_text} the curtains in the {room} a bit more.")
                return [SlotSet('command_type', None), SlotSet('device', None),
                        SlotSet('room', None), SlotSet('awaiting_info', None)]
            else:
                logger.error(f"Failed to adjust the curtain position: {response.status_code}, {response.text}")
                dispatcher.utter_message(
                    text=f"Sorry, I couldn't adjust the curtains in the {room}. Error: {response.status_code}")

        except Exception as e:
            logger.exception(f"Error adjusting curtain position: {str(e)}")
            dispatcher.utter_message(text=f"Sorry, there was an error adjusting the curtains: {str(e)}")

        return [SlotSet('command_type', None)]

    def _control_ac_temperature(self, dispatcher, command_type, room, temperature_value=None,
                                temperature_change_value=None):
        """设置或调整空调温度"""
        # 映射到Home Assistant实体
        ha_room = ROOM_MAPPINGS.get(room)

        # 构建实体ID
        entity_id = f"input_number.{ha_room}_ac_temperature"
        logger.info(f"Constructed entity ID: {entity_id}")

        # 首先获取当前空调温度
        try:
            current_state_response = requests.get(
                f"{HA_URL}/api/states/{entity_id}",
                headers=HA_HEADERS
            )

            if current_state_response.status_code != 200:
                logger.error(f"Failed to obtain the current temperature of the air conditioner: {current_state_response.status_code}")
                dispatcher.utter_message(text=f"Sorry, I couldn't determine the current temperature in the {room}.")
                return [SlotSet('command_type', None)]

            current_state = current_state_response.json()
            try:
                current_value = float(current_state.get("state", 24))  # 默认温度为24度
            except (ValueError, TypeError):
                logger.error(f"Invalid current temperature value: {current_state.get('state')}")
                current_value = 24  # 默认温度为24度

            # 确定目标温度值
            new_value = current_value  # 默认情况下保持当前温度

            if command_type == "set_temperature" and temperature_value is not None:
                # 直接设置为指定温度
                new_value = float(temperature_value)
                action_text = f"set to {new_value}°"
            elif command_type == "increase_vague":
                # 模糊增加温度（默认增加2度）
                new_value = min(30, current_value + 2)  # 设置上限为30度
                action_text = f"increased to {new_value}°"
            elif command_type == "decrease_vague":
                # 模糊减少温度（默认减少2度）
                new_value = max(16, current_value - 2)  # 设置下限为16度
                action_text = f"decreased to {new_value}°"
            elif command_type == "increase_specific" and temperature_change_value is not None:
                # 精确增加指定的温度
                change = float(temperature_change_value)
                new_value = min(30, current_value + change)  # 设置上限为30度
                action_text = f"increased by {change}° to {new_value}°"
            elif command_type == "decrease_specific" and temperature_change_value is not None:
                # 精确减少指定的温度
                change = float(temperature_change_value)
                new_value = max(16, current_value - change)  # 设置下限为16度
                action_text = f"decreased by {change}° to {new_value}°"
            else:
                logger.error(f"Invalid temperature adjustment command: {command_type}")
                dispatcher.utter_message(text=f"Sorry, I couldn't understand how to adjust the temperature.")
                return [SlotSet('command_type', None)]

            # 如果没有实际变化，通知用户
            if new_value == current_value:
                dispatcher.utter_message(text=f"The temperature in the {room} is already at {new_value}°.")
                return [SlotSet('command_type', None)]

            # 准备请求数据
            service = "input_number/set_value"
            data = {
                "entity_id": entity_id,
                "value": new_value
            }

            logger.info(f"Sending requests to Home Assistant - Services: {data}, data: {data}")

            # 发送请求到Home Assistant
            response = requests.post(
                f"{HA_URL}/api/services/{service}",
                headers=HA_HEADERS,
                json=data
            )

            if response.status_code == 200:
                # 同时开启空调（如果没开）
                ac_power_entity = f"input_boolean.{ha_room}_ac_power"
                ac_power_response = requests.get(
                    f"{HA_URL}/api/states/{ac_power_entity}",
                    headers=HA_HEADERS
                )

                if ac_power_response.status_code == 200:
                    ac_state = ac_power_response.json()
                    if ac_state.get("state") == "off":
                        # 空调关闭状态，需要打开
                        requests.post(
                            f"{HA_URL}/api/services/input_boolean/turn_on",
                            headers=HA_HEADERS,
                            json={"entity_id": ac_power_entity}
                        )
                        logger.info(f"The air conditioner was previously off and has turned on automatically")

                dispatcher.utter_message(text=f"I've {action_text} the temperature in the {room}.")
                return [SlotSet('command_type', None), SlotSet('device', None),
                        SlotSet('room', None), SlotSet('temperature_value', None),
                        SlotSet('temperature_change_value', None),
                        SlotSet('awaiting_info', None)]
            else:
                logger.error(f"Failed to adjust temperature: {response.status_code}, {response.text}")
                dispatcher.utter_message(
                    text=f"Sorry, I couldn't adjust the temperature in the {room}. Error: {response.status_code}")

        except Exception as e:
            logger.exception(f"Error adjusting temperature: {str(e)}")
            dispatcher.utter_message(text=f"Sorry, there was an error adjusting the temperature: {str(e)}")

        return [SlotSet('command_type', None)]

    def _control_ac_fan_speed(self, dispatcher, command_type, room, fan_speed=None):
        """设置或调整空调风速"""
        # 映射到Home Assistant实体
        ha_room = ROOM_MAPPINGS.get(room)

        # 构建实体ID
        entity_id = f"input_select.{ha_room}_ac_fan_speed"
        logger.info(f"The entity ID of the build: {entity_id}")

        # 获取当前风速
        try:
            current_state_response = requests.get(
                f"{HA_URL}/api/states/{entity_id}",
                headers=HA_HEADERS
            )

            if current_state_response.status_code != 200:
                logger.error(f"Failed to obtain the current wind speed of the air conditioner: {current_state_response.status_code}")
                dispatcher.utter_message(text=f"Sorry, I couldn't determine the current fan speed in the {room}.")
                return [SlotSet('command_type', None)]

            current_state = current_state_response.json()
            current_speed = current_state.get("state", "medium")  # 默认风速为中速

            # 风速排序
            speed_levels = ["low", "medium", "high"]

            # 确定目标风速
            new_speed = current_speed  # 默认情况下保持当前风速

            if command_type == "set_fan_speed" and fan_speed is not None:
                # 直接设置为指定风速
                new_speed = fan_speed
                action_text = f"set to {new_speed}"
            elif command_type == "increase_fan_speed":
                # 增加风速
                current_index = speed_levels.index(current_speed) if current_speed in speed_levels else 1  # 默认为中速(1)
                new_index = min(len(speed_levels) - 1, current_index + 1)  # 确保不超出最大索引
                new_speed = speed_levels[new_index]
                action_text = f"increased to {new_speed}"
            elif command_type == "decrease_fan_speed":
                # 减少风速
                current_index = speed_levels.index(current_speed) if current_speed in speed_levels else 1  # 默认为中速(1)
                new_index = max(0, current_index - 1)  # 确保不低于最小索引
                new_speed = speed_levels[new_index]
                action_text = f"decreased to {new_speed}"
            else:
                logger.error(f"Invalid wind speed adjustment command: {command_type}")
                dispatcher.utter_message(text=f"Sorry, I couldn't understand how to adjust the fan speed.")
                return [SlotSet('command_type', None)]

            # 如果没有实际变化，通知用户
            if new_speed == current_speed:
                if command_type == "increase_fan_speed":
                    dispatcher.utter_message(text=f"The fan in the {room} is already at the highest speed.")
                elif command_type == "decrease_fan_speed":
                    dispatcher.utter_message(text=f"The fan in the {room} is already at the lowest speed.")
                else:
                    dispatcher.utter_message(text=f"The fan speed in the {room} is already set to {new_speed}.")
                return [SlotSet('command_type', None)]

            # 准备请求数据
            service = "input_select/select_option"
            data = {
                "entity_id": entity_id,
                "option": new_speed
            }

            logger.info(f"Sending requests to Home Assistant - Services: {service}, data: {data}")

            # 发送请求到Home Assistant
            response = requests.post(
                f"{HA_URL}/api/services/{service}",
                headers=HA_HEADERS,
                json=data
            )

            if response.status_code == 200:
                # 同时开启空调（如果没开）
                ac_power_entity = f"input_boolean.{ha_room}_ac_power"
                ac_power_response = requests.get(
                    f"{HA_URL}/api/states/{ac_power_entity}",
                    headers=HA_HEADERS
                )

                if ac_power_response.status_code == 200:
                    ac_state = ac_power_response.json()
                    if ac_state.get("state") == "off":
                        # 空调关闭状态，需要打开
                        requests.post(
                            f"{HA_URL}/api/services/input_boolean/turn_on",
                            headers=HA_HEADERS,
                            json={"entity_id": ac_power_entity}
                        )
                        logger.info(f"The air conditioner was previously off and has turned on automatically")

                dispatcher.utter_message(text=f"I've {action_text} the fan speed in the {room}.")
                return [SlotSet('command_type', None), SlotSet('device', None),
                        SlotSet('room', None), SlotSet('fan_speed', None),
                        SlotSet('awaiting_info', None)]
            else:
                logger.error(f"Failed to adjust wind speed: {response.status_code}, {response.text}")
                dispatcher.utter_message(
                    text=f"Sorry, I couldn't adjust the fan speed in the {room}. Error: {response.status_code}")

        except Exception as e:
            logger.exception(f"Error adjusting wind speed: {str(e)}")
            dispatcher.utter_message(text=f"Sorry, there was an error adjusting the fan speed: {str(e)}")

        return [SlotSet('command_type', None)]

    def _control_ac_mode(self, dispatcher, room, ac_mode):
        """设置空调模式"""
        # 映射到Home Assistant实体
        ha_room = ROOM_MAPPINGS.get(room)

        # 构建实体ID
        entity_id = f"input_select.{ha_room}_ac_mode"
        logger.info(f"The entity ID of the build: {entity_id}")

        # 模式映射
        mode_mappings = {
            "cool": "cool",
            "cold": "cool",
            "cooling": "cool",
            "heat": "heat",
            "warm": "heat",
            "heating": "heat",
            "dry": "dry",
            "drying": "dry",
            "dehumidify": "dry",
            "dehumidification": "dry",
            "auto": "auto",
            "automatic": "auto"
        }

        # 规范化模式
        normalized_mode = mode_mappings.get(ac_mode.lower(), "auto")  # 默认为auto模式

        try:
            # 获取当前模式
            current_state_response = requests.get(
                f"{HA_URL}/api/states/{entity_id}",
                headers=HA_HEADERS
            )

            current_mode = "auto"  # 默认模式
            if current_state_response.status_code == 200:
                current_state = current_state_response.json()
                current_mode = current_state.get("state", "auto")

            # 如果没有实际变化，通知用户
            if normalized_mode == current_mode:
                dispatcher.utter_message(text=f"The AC in the {room} is already in {normalized_mode} mode.")
                return [SlotSet('command_type', None)]

            # 准备请求数据
            service = "input_select/select_option"
            data = {
                "entity_id": entity_id,
                "option": normalized_mode
            }

            logger.info(f"Sending requests to Home Assistant - Services: {service}, data: {data}")

            # 发送请求到Home Assistant
            response = requests.post(
                f"{HA_URL}/api/services/{service}",
                headers=HA_HEADERS,
                json=data
            )

            if response.status_code == 200:
                # 同时开启空调（如果没开）
                ac_power_entity = f"input_boolean.{ha_room}_ac_power"
                ac_power_response = requests.get(
                    f"{HA_URL}/api/states/{ac_power_entity}",
                    headers=HA_HEADERS
                )

                if ac_power_response.status_code == 200:
                    ac_state = ac_power_response.json()
                    if ac_state.get("state") == "off":
                        # 空调关闭状态，需要打开
                        requests.post(
                            f"{HA_URL}/api/services/input_boolean/turn_on",
                            headers=HA_HEADERS,
                            json={"entity_id": ac_power_entity}
                        )
                        logger.info(f"The air conditioner was previously off and has turned on automatically")

                dispatcher.utter_message(text=f"I've set the AC in the {room} to {normalized_mode} mode.")
                return [SlotSet('command_type', None), SlotSet('device', None),
                        SlotSet('room', None), SlotSet('ac_mode', None),
                        SlotSet('awaiting_info', None)]
            else:
                logger.error(f"Failed to set air conditioning mode: {response.status_code}, {response.text}")
                dispatcher.utter_message(
                    text=f"Sorry, I couldn't set the AC mode in the {room}. Error: {response.status_code}")

        except Exception as e:
            logger.exception(f"Error when setting air conditioning mode: {str(e)}")
            dispatcher.utter_message(text=f"Sorry, there was an error setting the AC mode: {str(e)}")

        return [SlotSet('command_type', None)]

    def _increase_light_brightness(self, dispatcher, device, room):
        """增加灯光亮度"""
        # 映射到Home Assistant实体
        ha_room = ROOM_MAPPINGS.get(room)

        # 构建实体ID
        power_entity_id = f"input_boolean.{ha_room}_light_power"
        brightness_entity_id = f"input_number.{ha_room}_light_brightness"
        logger.info(f"Constructed light entity ID: power={power_entity_id}, brightness={brightness_entity_id}")

        # 先获取当前灯光状态和亮度
        try:
            power_state_response = requests.get(
                f"{HA_URL}/api/states/{power_entity_id}",
                headers=HA_HEADERS
            )

            current_state_response = requests.get(
                f"{HA_URL}/api/states/{brightness_entity_id}",
                headers=HA_HEADERS
            )

            if power_state_response.status_code != 200 or current_state_response.status_code != 200:
                logger.error(f"Failed to obtain the current state or brightness of the light")
                dispatcher.utter_message(
                    text=f"Sorry, I couldn't determine the current brightness of the {device} in the {room}.")
                return [SlotSet('command_type', None)]

            power_state = power_state_response.json().get("state", "off")

            current_state = current_state_response.json()
            try:
                current_value = float(current_state.get("state", 0))
            except (ValueError, TypeError):
                logger.error(f"Invalid current brightness value: {current_state.get('state')}")
                current_value = 0  # 默认值

            # 调整幅度
            adjustment = 25  # 25%的调整幅度

            # 增加亮度，但不超过100%
            new_value = min(100, current_value + adjustment)

            logger.info(f"Light brightness adjustment: current value {current_value}%, new value {new_value}%")

            # 如果没有实际变化，通知用户
            if new_value == current_value:
                dispatcher.utter_message(text=f"The {device} in the {room} is already at maximum brightness.")
                return [SlotSet('command_type', None)]

            # 发送调整请求
            service = "input_number/set_value"
            data = {
                "entity_id": brightness_entity_id,
                "value": new_value
            }

            logger.info(f"Sending requests to Home Assistant - Services: {service}, data: {data}")

            response = requests.post(
                f"{HA_URL}/api/services/{service}",
                headers=HA_HEADERS,
                json=data
            )

            if response.status_code == 200:
                # 确保灯光开启
                if power_state == "off":
                    power_response = requests.post(
                        f"{HA_URL}/api/services/input_boolean/turn_on",
                        headers=HA_HEADERS,
                        json={"entity_id": power_entity_id}
                    )
                    logger.info(f"Brightness increased, make sure the light is on: {power_response.status_code}")

                dispatcher.utter_message(
                    text=f"I've increased the brightness of the {device} in the {room} to {new_value}%.")
                return [SlotSet('command_type', None), SlotSet('device', None),
                        SlotSet('room', None), SlotSet('awaiting_info', None)]
            else:
                logger.error(f"Failed to adjust brightness: {response.status_code}, {response.text}")
                dispatcher.utter_message(
                    text=f"Sorry, I couldn't adjust the brightness of the {device} in the {room}. Error: {response.status_code}")

        except Exception as e:
            logger.exception(f"Error adjusting brightness: {str(e)}")
            dispatcher.utter_message(text=f"Sorry, there was an error adjusting the brightness: {str(e)}")

        return [SlotSet('command_type', None)]

    def _decrease_light_brightness(self, dispatcher, device, room):
        """减少灯光亮度"""
        # 映射到Home Assistant实体
        ha_room = ROOM_MAPPINGS.get(room)

        # 构建实体ID
        power_entity_id = f"input_boolean.{ha_room}_light_power"
        brightness_entity_id = f"input_number.{ha_room}_light_brightness"
        logger.info(f"Constructed light entity ID: power={power_entity_id}, brightness={brightness_entity_id}")

        # 先获取当前灯光状态和亮度
        try:
            power_state_response = requests.get(
                f"{HA_URL}/api/states/{power_entity_id}",
                headers=HA_HEADERS
            )

            current_state_response = requests.get(
                f"{HA_URL}/api/states/{brightness_entity_id}",
                headers=HA_HEADERS
            )

            if power_state_response.status_code != 200 or current_state_response.status_code != 200:
                logger.error(f"Failed to obtain the current state or brightness of the light")
                dispatcher.utter_message(
                    text=f"Sorry, I couldn't determine the current brightness of the {device} in the {room}.")
                return [SlotSet('command_type', None)]

            power_state = power_state_response.json().get("state", "off")

            current_state = current_state_response.json()
            try:
                current_value = float(current_state.get("state", 0))
            except (ValueError, TypeError):
                logger.error(f"Invalid current brightness value: {current_state.get('state')}")
                current_value = 0  # 默认值

            # 调整幅度
            adjustment = 25  # 25%的调整幅度

            # 减少亮度，但不低于0%
            new_value = max(0, current_value - adjustment)

            logger.info(f"Light brightness adjustment: current value {current_value}%, new value {new_value}%")

            # 如果没有实际变化，通知用户
            if new_value == current_value:
                dispatcher.utter_message(text=f"The {device} in the {room} is already at minimum brightness.")
                return [SlotSet('command_type', None)]

            # 发送调整请求
            service = "input_number/set_value"
            data = {
                "entity_id": brightness_entity_id,
                "value": new_value
            }

            logger.info(f"Sending requests to Home Assistant - Services: {service}, data: {data}")

            response = requests.post(
                f"{HA_URL}/api/services/{service}",
                headers=HA_HEADERS,
                json=data
            )

            if response.status_code == 200:
                if new_value == 0:
                    # 如果亮度降到0，关闭灯光
                    if power_state == "on":
                        power_off_response = requests.post(
                            f"{HA_URL}/api/services/input_boolean/turn_off",
                            headers=HA_HEADERS,
                            json={"entity_id": power_entity_id}
                        )
                        logger.info(f"Brightness drops to 0, lights off: {power_off_response.status_code}")

                    dispatcher.utter_message(text=f"I've turned off the {device} in the {room}.")
                else:
                    # 确保灯光开启（如果当前是关闭状态）
                    if power_state == "off":
                        power_on_response = requests.post(
                            f"{HA_URL}/api/services/input_boolean/turn_on",
                            headers=HA_HEADERS,
                            json={"entity_id": power_entity_id}
                        )
                        logger.info(f"Brightness is greater than 0, ensuring the light is on: {power_on_response.status_code}")

                    dispatcher.utter_message(
                        text=f"I've decreased the brightness of the {device} in the {room} to {new_value}%.")

                return [SlotSet('command_type', None), SlotSet('device', None),
                        SlotSet('room', None), SlotSet('awaiting_info', None)]
            else:
                logger.error(f"Failed to adjust brightness: {response.status_code}, {response.text}")
                dispatcher.utter_message(
                    text=f"Sorry, I couldn't adjust the brightness of the {device} in the {room}. Error: {response.status_code}")

        except Exception as e:
            logger.exception(f"Error adjusting brightness: {str(e)}")
            dispatcher.utter_message(text=f"Sorry, there was an error adjusting the brightness: {str(e)}")

        return [SlotSet('command_type', None)]

    def _set_light_brightness(self, dispatcher, device, room, brightness):
        """设置灯光亮度"""
        # 确保亮度是有效值
        try:
            brightness_value = int(brightness)
            if brightness_value not in [0, 25, 50, 75, 100]:
                logger.error(f"Invalid brightness value: {brightness}")
                dispatcher.utter_message(text=f"Sorry, I need a valid brightness value (0%, 25%, 50%, 75%, or 100%).")
                return [SlotSet('command_type', None)]
        except (ValueError, TypeError):
            logger.error(f"Invalid brightness value: {brightness}")
            dispatcher.utter_message(text=f"Sorry, I need a valid brightness value (0%, 25%, 50%, 75%, or 100%).")
            return [SlotSet('command_type', None)]

        # 映射到Home Assistant实体
        ha_room = ROOM_MAPPINGS.get(room)

        # 构建实体ID
        power_entity_id = f"input_boolean.{ha_room}_light_power"
        brightness_entity_id = f"input_number.{ha_room}_light_brightness"
        logger.info(f"Constructed light entity ID: switch={power_entity_id}, brightness={brightness_entity_id}")

        try:
            # 首先检查灯光当前状态
            power_state_response = requests.get(
                f"{HA_URL}/api/states/{power_entity_id}",
                headers=HA_HEADERS
            )

            if power_state_response.status_code == 200:
                power_state = power_state_response.json().get("state", "off")
                logger.info(f"Current lighting status: {power_state}")

                # 设置亮度
                brightness_service = "input_number/set_value"
                brightness_data = {
                    "entity_id": brightness_entity_id,
                    "value": brightness_value
                }

                brightness_response = requests.post(
                    f"{HA_URL}/api/services/{brightness_service}",
                    headers=HA_HEADERS,
                    json=brightness_data
                )

                if brightness_response.status_code != 200:
                    logger.error(f"Failed to set brightness: {brightness_response.status_code}")
                    dispatcher.utter_message(
                        text=f"Sorry, I couldn't set the brightness of the {device} in the {room}."
                    )
                    return [SlotSet('command_type', None)]

                # 根据亮度值和当前灯光状态执行联动
                if brightness_value == 0:
                    # 亮度为0%，关闭灯光
                    if power_state == "on":
                        power_response = requests.post(
                            f"{HA_URL}/api/services/input_boolean/turn_off",
                            headers=HA_HEADERS,
                            json={"entity_id": power_entity_id}
                        )
                        logger.info(f"Brightness is 0%, turn off the light: {power_response.status_code}")

                    dispatcher.utter_message(text=f"I've turned off the {device} in the {room}.")
                else:
                    # 亮度不为0%，确保灯光打开
                    if power_state == "off":
                        power_response = requests.post(
                            f"{HA_URL}/api/services/input_boolean/turn_on",
                            headers=HA_HEADERS,
                            json={"entity_id": power_entity_id}
                        )
                        logger.info(f"Brightness is not 0%, turn on the light: {power_response.status_code}")

                    dispatcher.utter_message(
                        text=f"I've set the {device} in the {room} to {brightness_value}% brightness.")

                return [SlotSet('command_type', None), SlotSet('device', None),
                        SlotSet('room', None), SlotSet('brightness', None),
                        SlotSet('awaiting_info', None)]
            else:
                logger.error(f"Failed to get the light status: {power_state_response.status_code}")
                dispatcher.utter_message(
                    text=f"Sorry, I couldn't determine the current state of the {device} in the {room}."
                )

        except Exception as e:
            logger.exception(f"Error setting brightness: {str(e)}")
            dispatcher.utter_message(text=f"Sorry, there was an error setting the brightness: {str(e)}")

        return [SlotSet('command_type', None)]