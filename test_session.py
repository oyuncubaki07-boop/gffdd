import asyncio
import json
from pathlib import Path
from google import genai
from google.genai import types

keys = json.loads(Path('config/api_keys.json').read_text(encoding='utf-8'))
LIVE_MODEL = 'models/gemini-2.5-flash-native-audio-preview-12-2025'

async def test():
    client = genai.Client(api_key=keys['gemini_api_key'])
    config = {'response_modalities': ['AUDIO']}

    send_queue = asyncio.Queue()
    results = {'turns': 0}

    async with client.aio.live.connect(model=LIVE_MODEL, config=config) as session:
        print('BAGLANTI OK')

        async def sender():
            while True:
                text = await send_queue.get()
                if text is None:
                    break
                await session.send_client_content(
                    turns=[types.Content(role='user', parts=[types.Part(text=text)])],
                    turn_complete=True
                )
                print(f'GONDERILDI: {text}')

        async def receiver():
            async for response in session.receive():
                sc = getattr(response, 'server_content', None)
                if sc and sc.turn_complete:
                    results['turns'] += 1
                    print(f'>>> TURN {results["turns"]} TAMAMLANDI <<<')
                    if results['turns'] == 1:
                        await send_queue.put('nasılsın')
                    elif results['turns'] >= 2:
                        print('BASARILI — iki turn de calisti')
                        await send_queue.put(None)
                        return

        await send_queue.put('merhaba')
        await asyncio.gather(sender(), receiver())

asyncio.run(test())