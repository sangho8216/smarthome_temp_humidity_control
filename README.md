# Smart Home Temperature & Humidity Control (Home Assistant)

라즈베리 파이(Docker Home Assistant + Matter Server)와 **Aqara 온습도계(Matter)**, **Broadlink RM mini 3**를 연동해 일반 IR 리모컨 가습기를 스마트 기기처럼 제어하고 거실 습도를 자동 유지하는 프로젝트입니다.

---

## 주요 기능

1. **IR 가습기 커스텀 통합구성요소 (`custom_components/ir_humidifier`)**
   - 일반 IR 리모컨 가습기를 Home Assistant의 독립된 **기기(Device)** 로 등록
   - **Broadlink RM mini 3 (`remote.broadlink_rm3`)** 를 통해 100% 로컬 IR 제어
   - **3초 길게 누르기(Long Press)** 가 필요한 NEC IR 버튼(`전원`, `수면모드`)을 단일 Broadlink Raw 패킷(원본 프레임 + 108ms 주기 NEC 리피트 27회)으로 정밀 송신
   - **가습기 상태 플래그 추적 센서**:
     - `전원 상태`: `OFF` ↔ `ON`
     - `미스트 설정값`: 전원 `ON` 시 자동 `M`, 이후 버튼 누를 때마다 `H → M → L` 순환
     - `타이머 설정값`: `10 → 9 → … → 0 → SC → 10` 순환
     - `수면모드 상태`: `OFF` ↔ `ON`
   - **상태 동기화 버튼**: 실물 리모컨 사용 등으로 플래그가 어긋났을 때 IR 신호 없이 상태만 맞추는 `플래그 OFF 초기화`, `플래그 ON(M) 동기화` 제공
   - **자동 제어 토글 스위치 (`습도 자동 제어`)**: 기기 카드 안에서 습도 자동화를 원터치로 ON/OFF

2. **거실 습도 자동화 (`config/automations.yaml`)**
   - Matter로 연동된 Aqara 거실 온습도계 기준:
     - **습도 ≤ 40%**: 가습기 자동 `ON` (미스트 `M` 유지)
     - **습도 > 50%**: 가습기 자동 `OFF`
     - **40.1% ~ 50.0%**: 히스테리시스 구간으로 현재 상태 유지

3. **IR 학습 & Broadlink 변환 스크립트 (`scripts/`)**
   - `scripts/ir_remote.py`: 라즈베리 파이 GPIO IR 수신기로 리모컨 NEC 파형(`ir-ctl`) 학습 및 송신
   - `scripts/convert_broadlink.py`: 학습한 `ir-ctl` 펄스/스페이스 파일(`ir_codes/*.txt`)을 Broadlink RM3용 Base64 JSON(`broadlink_codes.json`)으로 변환
   - `scripts/ensure-lan-route.sh`: 라즈베리 파이 `wlan0`에서 내부망 서브넷 라우팅 누락 방지용 NetworkManager 디스패처 스크립트

---

## 디렉터리 구조

```text
.
├── custom_components/
│   └── ir_humidifier/          # Home Assistant 커스텀 통합구성요소
│       ├── __init__.py         # HumidifierController (상태 플래그 + Broadlink RM3 송신)
│       ├── button.py           # 제어 버튼 4종 + 동기화 버튼 2종
│       ├── sensor.py           # 상태 플래그 센서 4종
│       ├── switch.py           # 습도 자동 제어 ON/OFF 스위치
│       ├── config_flow.py      # UI 기기 추가 / 자동 발견 플로우
│       ├── manifest.json
│       ├── strings.json
│       └── translations/
├── config/
│   ├── configuration.yaml      # Home Assistant 기본 설정 예시
│   ├── automations.yaml        # 거실 습도 40% 이하 ON / 50% 초과 OFF 자동화 예시
│   └── broadlink_codes.json    # 변환된 Broadlink RM3 Base64 IR 코드
├── ir_codes/                   # ir-ctl로 학습한 가습기 NEC 원본 파형
│   ├── power.txt
│   ├── mist.txt
│   └── timer.txt
├── scripts/
│   ├── convert_broadlink.py    # ir-ctl 파형 -> Broadlink Base64 변환기
│   ├── ir_remote.py            # 라즈베리 파이 GPIO IR 학습/송신 도구
│   └── ensure-lan-route.sh     # 라즈베리 파이 LAN 라우팅 유지 스크립트
└── docker-compose.example.yml  # Home Assistant + Matter Server 실행 예시
```

---

## 설치 및 적용 방법

### 1. Home Assistant & Matter Server 실행
`docker-compose.example.yml`을 참고해 라즈베리 파이에서 Docker 컨테이너를 실행합니다.

```bash
cp docker-compose.example.yml docker-compose.yml
docker compose up -d
```

### 2. Broadlink RM mini 3 연동
1. BroadLink 앱에서 RM3를 2.4GHz Wi-Fi에 연결한 뒤, 기기 설정 → 속성에서 **장치 잠금(Lock device)을 OFF**로 변경합니다.
2. Home Assistant의 `설정 → 기기 및 서비스 → + 통합구성요소 추가 → Broadlink`에서 RM3의 IP 주소를 입력해 추가합니다.
3. 생성된 원격 제어 엔티티 ID가 `remote.broadlink_rm3`가 아니라면 `custom_components/ir_humidifier/__init__.py`의 `BROADLINK_REMOTE_ENTITY` 값을 수정합니다.

### 3. 커스텀 통합구성요소 및 IR 코드 복사
```bash
# Home Assistant config 디렉터리로 복사
cp -r custom_components/ir_humidifier <HA_CONFIG_DIR>/custom_components/
cp config/broadlink_codes.json <HA_CONFIG_DIR>/broadlink_codes.json
```

*(직접 학습한 다른 가습기 IR 코드를 쓰려면 `ir_codes/*.txt`를 교체한 뒤 아래 명령으로 `broadlink_codes.json`을 다시 생성합니다.)*
```bash
python3 scripts/convert_broadlink.py --input-dir ir_codes --output config/broadlink_codes.json
```

### 4. `configuration.yaml` 및 `automations.yaml` 적용
- `config/configuration.yaml`에 `ir_humidifier:` 항목을 추가합니다.
- `config/automations.yaml`의 `sensor.living_room_humidity`를 본인의 Home Assistant 온습도계 습도 엔티티 ID로 수정합니다.
- Home Assistant 재시작 후 `설정 → 기기 및 서비스`에서 발견된 **무선 가습기**를 추가합니다.
