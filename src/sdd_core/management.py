"""Thin distribution entry point. Reuse installers and owned-process primitives."""
import argparse
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time

PRODUCTS=('core','monitor','team','sync')


def load(source, name):
    loader=importlib.machinery.SourceFileLoader('_specthread_'+name.replace('-','_'),str(source/name))
    spec=importlib.util.spec_from_loader(loader.name,loader);module=importlib.util.module_from_spec(spec);loader.exec_module(module)
    return module


def executable(environment):return environment/('Scripts/python.exe' if os.name=='nt' else 'bin/python')


def process_control(args):
    """Run once in the installed product interpreter, never a resident controller."""
    from .processes import identity,same_process,owned_cleanup
    action=args[0]
    if action=='identity':value=identity(int(args[1]))
    else:
        owner=json.loads(args[1]);process=same_process(owner)
        value={'running':process is not None}
        if action=='stop' and process is not None:owned_cleanup([*process.children(recursive=True),process])
    print(json.dumps(value),flush=True)


def control(source, python, action, value):
    code='import sys;sys.path.insert(0,sys.argv[1]);from sdd_core.management import process_control;process_control(sys.argv[2:])'
    result=subprocess.run([str(python),'-I','-X','utf8','-c',code,str(source/'src'),action,
                           str(value) if action=='identity' else json.dumps(value)],
                          capture_output=True,text=True,encoding='utf-8',env=utf8(),timeout=15)
    if result.returncode:raise ValueError('Process identity unavailable; no process was guessed or stopped. '+result.stderr[-1000:])
    return json.loads(result.stdout)


def utf8():return {**os.environ,'PYTHONUTF8':'1','PYTHONIOENCODING':'utf-8'}


def monitor_python(project):
    path=project/('monitor.cmd' if os.name=='nt' else 'monitor')
    if not path.is_file() or path.is_symlink():raise ValueError('Monitor is not installed for this project')
    text=path.read_text(encoding='utf-8')
    if 'SpecThread managed Monitor launcher' not in '\n'.join(text.splitlines()[:2]):raise ValueError('Unmanaged Monitor launcher')
    for line in text.splitlines():
        if ' -I -X utf8 -m specthread_monitor.server' in line:
            prefix=line.split(' -I -X utf8 -m',1)[0].removeprefix('exec ')
            name=prefix.strip('"').replace('%%','%') if os.name=='nt' else shlex.split(prefix)[0]
            python=Path(name)
            if python.is_file():return python
    raise ValueError('Monitor interpreter is missing; update the installed Monitor')


def project_path(options, cache, *, required=True):
    if options.project:return options.project.expanduser().resolve(strict=True)
    if (Path.cwd()/'.specify/spec-thread.json').is_file():return Path.cwd().resolve()
    remembered=cache/'last-project.json'
    if remembered.is_file():
        value=json.loads(remembered.read_text(encoding='utf-8'))
        path=Path(value['project']).expanduser()
        if path.is_dir():return path.resolve()
    if (Path.cwd()/'.specify/spec-thread.json').is_file():return Path.cwd().resolve()
    if required:raise ValueError('Specify --project APP; no target project is selected')


def runtime(source, options, cache):
    if options.product=='team':
        data=(options.data_dir or source/'team-data').resolve()
        return executable(data/'runtime'),data/'manager-process.json'
    project=project_path(options,cache)
    if options.product=='monitor':return monitor_python(project),project/'.specify/.spec-thread-local/monitor-process.json'
    raise ValueError('Only Monitor and Team have server start/stop operations')


def read_owner(path):
    if path.is_symlink():raise ValueError('Managed process lease cannot be a symlink')
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else None


def server(source, options, cache, extra):
    python,lease=runtime(source,options,cache)
    if not python.is_file():raise ValueError('Install the selected product first')
    owner=read_owner(lease)
    if options.action in ('status','stop'):
        if owner is None:return {'product':options.product,'running':False}
        state=control(source,python,'stop' if options.action=='stop' else 'status',owner)
        if options.action=='stop' or not state['running']:lease.unlink(missing_ok=True)
        return {'product':options.product,'running':False if options.action=='stop' else state['running']}
    if owner and control(source,python,'status',owner)['running']:
        return {'product':options.product,'running':True,'action':'already_started'}
    if options.product=='monitor':
        if '--session' in extra:raise ValueError('Managed server start does not launch Agents; use the existing interactive Monitor command for an explicit native session')
        command=[str(python),'-I','-X','utf8','-m','specthread_monitor.server','--root',str(project_path(options,cache)),*extra]
    else:
        team=load(source,'specthread-team');data=(options.data_dir or source/'team-data').resolve()
        if options.background and not team.has_pm(data/'team.sqlite'):
            raise ValueError('First start Team without --background to initialize the PM using the existing interactive flow')
        command=[sys.executable,'-X','utf8',str(source/'specthread-team'),'start','--data-dir',str(data),*extra]
    # Verify lifecycle support before spawning; old standalone Team installs may need update.
    control(source,python,'identity',os.getpid())
    lease.parent.mkdir(parents=True,exist_ok=True)
    # A runtime PID lease and optional existing server output are not a workflow DB.
    log=None
    if options.background:
        log=os.fdopen(os.open(lease.with_suffix('.log'),os.O_WRONLY|os.O_CREAT|os.O_APPEND,0o600),'ab')
    child=subprocess.Popen(command,cwd=Path.cwd(),env=utf8(),stdin=subprocess.DEVNULL if options.background else None,
                           stdout=log,stderr=subprocess.STDOUT if log else None)
    try:
        owner=control(source,python,'identity',child.pid)
        if owner is None:raise ValueError('Server exited during startup; inspect its actual output')
        if lease.is_symlink():raise ValueError('Managed process lease changed to a symlink')
        descriptor=os.open(lease,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
        with os.fdopen(descriptor,'w',encoding='utf-8') as stream:json.dump(owner,stream)
        if options.background:
            time.sleep(.2)
            if child.poll() is not None:raise ValueError('Server startup failed; inspect '+str(lease.with_suffix('.log')))
            return {'product':options.product,'running':True,'log':str(lease.with_suffix('.log'))}
        try:return {'product':options.product,'exit_code':child.wait(),'running':False}
        finally:lease.unlink(missing_ok=True)
    except BaseException:
        if child.poll() is None:
            try:control(source,python,'stop',owner or {'pid':child.pid,'created':-1})
            except (OSError,ValueError):child.terminate()
        raise
    finally:
        if log:log.close()


def main(source, argv):
    parser=argparse.ArgumentParser(prog='specthread',description='Common local product entry point; no automatic download or update')
    parser.add_argument('action',choices=('install','update','start','stop','status','connect','publish'))
    parser.add_argument('product',nargs='?',choices=PRODUCTS)
    parser.add_argument('--project',type=Path);parser.add_argument('--data-dir',type=Path)
    parser.add_argument('--background',action='store_true')
    if argv and argv[0] in ('connect','publish'):argv=[argv[0],'sync',*argv[1:]]
    options,extra=parser.parse_known_args(argv)
    source=source.resolve();cache=Path(os.environ.get('SPEC_THREAD_CACHE',Path.home()/'.cache/spec-thread')).expanduser().resolve()
    try:
        if '--all' in extra:raise ValueError('Use specthread install/update --all without a product name')
        if options.background and options.action!='start':raise ValueError('--background is only for server start')
        if options.action in ('status','stop') and extra:raise ValueError('Unknown status/stop options: '+str(extra))
        if options.action in ('connect','publish'):
            project=project_path(options,cache);runner=project/'specthread'
            if not runner.is_file():raise ValueError('Install the project Core/Sync connection first')
            python=executable(cache/'sync/runtime')
            command=[str(python),'-I','-X','utf8','-m','specthread_sync.project',options.action,*extra] if python.is_file() else [sys.executable,'-X','utf8',str(runner),options.action,*extra]
            return subprocess.call(command,cwd=project,env=utf8())
        if options.product is None:
            if options.action!='status':raise ValueError('Select core, monitor, team or sync')
            rows=[]
            for product in PRODUCTS:
                options.product=product
                try:rows.append(status(source,options,cache))
                except (OSError,ValueError,KeyError) as error:rows.append({'product':product,'status':'unavailable','reason':str(error)})
            print(json.dumps(rows,ensure_ascii=False));return 0
        if options.action=='status':result=status(source,options,cache)
        elif options.action in ('start','stop'):result=server(source,options,cache,extra)
        elif options.product in ('core','monitor'):
            target=['--project',str(options.project.expanduser().resolve(strict=True))] if options.project else []
            command=[sys.executable,'-X','utf8',str(source/'specthread'),options.action,*target,*extra]
            if options.product=='monitor':command=[sys.executable,'-X','utf8',str(source/'specthread'),'install',*target,'--monitor',*extra]
            return subprocess.call(command,env=utf8())
        elif options.product=='team':
            data=(options.data_dir or source/'team-data').resolve()
            owner=read_owner(data/'manager-process.json')
            python=executable(data/'runtime')
            if owner and python.is_file() and control(source,python,'status',owner)['running']:
                raise ValueError('Stop the managed Team server before installing/updating its runtime')
            return subprocess.call([sys.executable,'-X','utf8',str(source/'specthread-team'),'install',
                                    '--data-dir',str((options.data_dir or source/'team-data').resolve()),*extra],env=utf8())
        else:
            if set(extra)-{'--ssl-trust','--yes'}:raise ValueError('Unknown Sync install options: '+str(extra))
            environment=cache/'sync/runtime'
            load(source,'specthread').install_packages(environment,[str(source/'sync')],'--ssl-trust' in extra,
                                                       interactive=sys.stdin.isatty() and '--yes' not in extra)
            result={'product':'sync','status':'installed','python':str(executable(environment))}
        print(json.dumps(result,ensure_ascii=False));return result.get('exit_code',0)
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as error:
        print(json.dumps({'status':'error','product':options.product,'reason':str(error),
                          'recovery':'Correct the selected product/target or use its existing diagnostic interface; independent products are preserved.'},ensure_ascii=False),file=sys.stderr)
        return 1


def status(source, options, cache):
    if options.product in ('monitor','team'):
        installed=False
        try:
            python,_=runtime(source,options,cache);installed=python.is_file()
            return {'installed':installed,**server(source,options,cache,[])}
        except ValueError as error:return {'product':options.product,'installed':installed,'status':'unavailable','reason':str(error)}
    if options.product=='sync':return {'product':'sync','installed':executable(cache/'sync/runtime').is_file()}
    project=project_path(options,cache);marker=project/'.specify/spec-thread.json'
    value=json.loads(marker.read_text(encoding='utf-8')) if marker.is_file() else {}
    return {'product':'core','project':str(project),'installed':bool(value),'version':value.get('core_version'),'quality':value.get('quality')}
