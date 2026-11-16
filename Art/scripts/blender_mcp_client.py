"""Cliente para el servidor MCP oficial de Blender instalado en esta máquina.

Ejecutar con el Python del entorno donde está instalado mcp. No modifica la
configuración de Codex, Blender ni la escena abierta.
"""
import argparse
import asyncio
import json
from datetime import timedelta
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def run(args):
    server = Path(args.server_dir)
    params = StdioServerParameters(
        command=str(server / '.venv/bin/blender-mcp'),
        args=['--transport', 'stdio'], cwd=str(server),
        env={'BLENDER_PATH': args.blender},
    )
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer, read_timeout_seconds=timedelta(seconds=150)) as session:
            initialized = await session.initialize()
            if args.tool == 'list':
                inventory = await session.list_tools()
                value = {'server': initialized.serverInfo.model_dump(), 'tools': [t.model_dump() for t in inventory.tools]}
            else:
                payload = {'blend_file': str(Path(args.blend).resolve())}
                if args.code_file:
                    script = Path(args.code_file).resolve()
                    payload['code'] = 'from pathlib import Path\nexec(compile(Path(' + repr(str(script)) + ').read_text(), ' + repr(str(script)) + ', "exec"))'
                response = await session.call_tool(args.tool, payload)
                value = response.model_dump(mode='json')
            if args.output:
                Path(args.output).write_text(json.dumps(value, ensure_ascii=False, indent=2))
            for item in value.get('content', []):
                if item.get('type') == 'text':
                    print(item['text'])
            if args.tool == 'list':
                print(json.dumps(value, ensure_ascii=False))
            if value.get('isError'):
                raise SystemExit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--server-dir', default=str(Path.home() / '.config/Claude/Claude Extensions/ant.dir.gh.blender.blender-mcp'))
    parser.add_argument('--blender', default=str(Path.home() / 'blender/blender'))
    parser.add_argument('--tool', default='execute_blender_code_for_cli')
    parser.add_argument('--blend')
    parser.add_argument('--code-file')
    parser.add_argument('--output')
    asyncio.run(run(parser.parse_args()))
