"""Bounded file/stdin adapters feeding the same Core object validators."""
from copy import deepcopy
from pathlib import Path
import json
import queue
import sys
import threading

MAX_BYTES = 1024 * 1024
STDIN_TIMEOUT = 5


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'중복 JSON 키: {key}')
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f'JSON 유한 숫자가 아닙니다: {value}')


def parse(value):
    if isinstance(value, dict):
        return deepcopy(value)
    if isinstance(value, bytes):
        if len(value) > MAX_BYTES:
            raise ValueError('JSON 입력은 1 MiB 이하여야 합니다')
        value = value.decode('utf-8-sig')
    if not isinstance(value, str) or not value.strip():
        raise ValueError('비어 있지 않은 UTF-8 JSON 객체가 필요합니다')
    if len(value.encode('utf-8')) > MAX_BYTES:
        raise ValueError('JSON 입력은 1 MiB 이하여야 합니다')
    try:
        data = json.loads(value, object_pairs_hook=_pairs, parse_constant=_constant)
    except (json.JSONDecodeError, RecursionError) as error:
        raise ValueError('유효한 완전한 JSON 객체를 전달하세요') from error
    if not isinstance(data, dict):
        raise ValueError('계획: JSON 객체가 필요합니다')
    return data


def read_plan(source):
    if isinstance(source, dict):
        return parse(source)
    if source is None:
        raise ValueError('JSON 입력이 필요합니다. --stdin 또는 기존 파일 경로를 지정하세요')
    with Path(source).open('rb') as stream:
        return parse(stream.read(MAX_BYTES + 1))


def read_stdin(stream=None, *, timeout=STDIN_TIMEOUT):
    stream = sys.stdin if stream is None else stream
    if stream.isatty():
        raise ValueError('--stdin에는 JSON을 파이프·here-document 또는 호스트 stdin으로 전달하세요')
    result = queue.Queue(maxsize=1)
    def consume():
        try:
            result.put((True, getattr(stream, 'buffer', stream).read(MAX_BYTES + 1)))
        except Exception as error:
            result.put((False, error))
    # A stalled producer must not keep this command alive, including on Windows.
    threading.Thread(target=consume, daemon=True).start()
    try:
        success, value = result.get(timeout=timeout)
    except queue.Empty as error:
        raise ValueError('stdin JSON 대기 시간이 초과됐습니다. 입력과 EOF를 함께 전달하세요') from error
    if not success:
        raise ValueError('stdin JSON을 읽을 수 없습니다') from value
    return parse(value)
