from device_manager import device_manager

print('truck2鐨勮�澶囩姸鎬?', device_manager.get_device_state('truck2'))
device_state = device_manager.get_device_state('truck2')
print('璁惧�鐘舵€佷笉涓篘one:', device_state is not None)

if device_state:
    state_dict = device_state.model_dump()
    non_none_fields = {k: v for k, v in state_dict.items() if v is not None}
    print('闈濶one瀛楁�鏁伴噺:', len(non_none_fields))
    print('鍓嶅嚑涓�瓧娈?', dict(list(non_none_fields.items())[:10]))
    print('鐘舵€佺ず渚?(鍏ㄩ儴):', non_none_fields)
else:
    print('璁惧�鐘舵€佷负None')
