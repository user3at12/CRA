import socket, os, struct
class pgclient:
    def __init__(self):
        self.host = os.environ.get("DB_HOST", "127.0.0.1")
        self.port = int(os.environ.get("DB_PORT", 5432))
        self.user = os.environ.get("DB_USER", "postgres")
        self.database = os.environ.get("DB_NAME", "test")
        self.socket = None

    def _write_startup_message(self) -> bytes:
        params = {
            "user": self.user,
            "database": self.database,
        }
        payload = struct.pack(">I", 196608)
        for k, v in params.items():
            payload += k.encode() + b'\x00' + v.encode() + b'\x00'
        payload += b'\x00'
        return struct.pack(">I", len(payload) + 4) + payload

    def _read_authentication(self):
        hdr = self.socket.recv(5)
        if not hdr:
            raise Exception("Connection closed")

        msg_type = hdr[0:1]
        length = struct.unpack(">I", hdr[1:5])[0]
        payload = self.socket.recv(length - 4)

        if msg_type == b'R':  
            code = struct.unpack(">I", payload[:4])[0]
            if code == 0:
                self.socket.recv(4096)
                return True
            else:
                raise Exception(f"Unsupported auth method: {code}")
        elif msg_type == b'E':  
            raise Exception("Error from server: " + payload.decode(errors="replace"))
        else:
            raise Exception(f"Unexpected message type: {msg_type}")
        
    def run_query(self, query: str, params: list = None,content_length=None):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.connect((self.host, self.port))
        self.socket.sendall(self._write_startup_message())
        self._read_authentication()

        stmt_name = b'\x00'
        query_encoded = query.encode() + b'\x00'

        param_type_count = struct.pack(">h", len(params) if params else 0)
        param_oids = b''.join(
            struct.pack(">I", 23) if isinstance(p, int) else struct.pack(">I", 25)
            for p in (params or [])
        )
        parse_payload = stmt_name + query_encoded + param_type_count + param_oids
        parse_msg = b'P' + struct.pack(">I", len(parse_payload) + 4) + parse_payload


        portal = b'\x00'
        statement = b'\x00'
        param_fmt_count = struct.pack(">h", 0) 
        param_count = struct.pack(">h", len(params) if params else 0)
        param_values = b''.join(
            struct.pack(">I", len(str(p).encode())) + str(p).encode()
            for p in (params or [])
        )
        result_fmt_count = struct.pack(">h", 0)

        
        bind_payload = portal + statement + param_fmt_count + param_count + param_values + result_fmt_count
        length = content_length + 16 if content_length and content_length > 0 else len(bind_payload)
        bind_msg = b'B' + struct.pack(">I", length) + bind_payload

        exec_payload = b'\x00' + struct.pack(">I", 0)
        exec_msg = b'E' + struct.pack(">I", len(exec_payload) + 4) + exec_payload

        sync_msg = b'S' + struct.pack(">I", 4)
        self.socket.sendall(parse_msg + bind_msg + exec_msg + sync_msg)

        data = []
        columns = []

        while True:
            header = self.socket.recv(5)
            if not header:
                break

            msg_type = header[0:1]
            length = struct.unpack(">I", header[1:5])[0]
            payload = b''
            while len(payload) < length - 4:
                payload += self.socket.recv(length - 4 - len(payload))

            if msg_type == b'1':  
                continue
            elif msg_type == b'2': 
                continue
            elif msg_type == b'3':
                continue
            elif msg_type == b'T':
                num_cols = struct.unpack(">h", payload[:2])[0]
                offset = 2
                columns = []
                for _ in range(num_cols):
                    end = payload.find(b'\x00', offset)
                    name = payload[offset:end].decode()
                    columns.append(name)
                    offset = end + 1 + 18  
            elif msg_type == b'D':
                num_cols = struct.unpack(">h", payload[:2])[0]
                offset = 2
                row = {}
                for i in range(num_cols):
                    col_len = struct.unpack(">i", payload[offset:offset+4])[0]
                    offset += 4
                    col_name = columns[i] if i < len(columns) else f"col{i}"
                    if col_len == -1:
                        row[col_name] = None
                    else:
                        row[col_name] = payload[offset:offset+col_len].decode(errors="replace")
                        offset += col_len
                data.append(row)
            elif msg_type == b'C':
                continue
            elif msg_type == b'Z': 
                break
            elif msg_type == b'E': 
                self.socket.close()
                raise Exception(f"[PostgreSQL Error] {payload.decode(errors='replace')}")
            else:
                self.socket.close()
                raise Exception(f"Unexpected message type: {msg_type}")

        self.socket.close()
        return data
