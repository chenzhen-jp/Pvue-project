# Configuration System

This directory contains the centralized configuration system for the Remote Control API.

## Files

- `config.ini`: Main configuration file containing all parameters in INI format
- `config_parser.py`: Python module to parse and access configuration values from the INI file

## Structure

The configuration is organized into the following sections:

### [Server]
- `host`: Server host address (default: 0.0.0.0)
- `port`: Server port (default: 8000)
- `debug`: Debug mode (default: false)
- `cors_origins`: CORS allowed origins (default: *)

### [Communication]
- `zmq_timeout`: ZeroMQ timeout in milliseconds (default: 5000)
- `heartbeat_interval`: Heartbeat interval in milliseconds (default: 200)

### [Image]
- `img_default_port`: Default image port (default: 5559)
- `forward_quality`: Image forwarding quality (default: 90)
- `supported_formats`: Supported image formats (default: jpeg,jpg,png)
- `max_width`: Maximum image width (default: 1920)
- `max_height`: Maximum image height (default: 1080)

### [Logging]
- `log_level`: Log level (default: INFO)
- `enable_debug_logging`: Enable debug logging (default: false)

### [DeviceMapping]
- `device_id_X`: Maps device IDs to device names

### [DeviceImagePorts]
- `X_port`: Image ports for each device

### [DeviceX]
- Configuration for each individual device (X from 1 to 6)