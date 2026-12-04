# HTTP 接口

先向 `POST /api/auth/login` 提交 username 和 password，用响应 data.token 构造 Authorization: Bearer 请求头。聊天请求体示例 `{"messages":[{"role":"user","content":"明天下午三点，4个人开会，开一小时"}]}`。确认时保留前一条 assistant 消息中的方案号。业务错误可使用 HTTP 200 返回，客户端还要读取业务 code。完整请求与响应模型可在本机 /docs 查看。

| 方法 | 路径 | 处理函数 |
|---|---|---|
| POST | `/api/ai/chat` | `chat` |
| POST | `/api/ai/chat/stream` | `chat_stream` |
| POST | `/api/auth/login` | `login` |
| POST | `/api/auth/register` | `register` |
| GET | `/api/equipment/list` | `get_equipment_list` |
| POST | `/api/equipment` | `create_equipment` |
| PUT | `/api/equipment/{equipment_id}` | `update_equipment` |
| DELETE | `/api/equipment/{equipment_id}` | `delete_equipment` |
| POST | `/api/files/upload` | `upload` |
| GET | `/api/lab/list` | `get_lab_list` |
| GET | `/api/lab/{lab_id}` | `get_lab` |
| POST | `/api/lab` | `create_lab` |
| PUT | `/api/lab/{lab_id}` | `update_lab` |
| DELETE | `/api/lab/{lab_id}` | `delete_lab` |
| GET | `/api/reservation/list` | `get_reservation_list` |
| POST | `/api/reservation` | `create_reservation` |
| PUT | `/api/reservation/{reservation_id}/cancel` | `cancel_reservation` |
| PUT | `/api/reservation/{reservation_id}/audit` | `audit_reservation` |
| GET | `/api/user/info` | `get_user_info` |
| PUT | `/api/user/update` | `update_user_info` |
| PUT | `/api/user/password` | `update_password` |
| GET | `/api/user/list` | `get_user_list` |
| POST | `/api/user` | `create_user` |
| PUT | `/api/user/{user_id}` | `update_user` |
| DELETE | `/api/user/{user_id}` | `delete_user` |
