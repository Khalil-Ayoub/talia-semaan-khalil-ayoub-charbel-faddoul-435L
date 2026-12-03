"""Profile real service routes with real HTTP dependencies and a disposable DB."""
import argparse
import cProfile
from datetime import datetime,timezone
import hashlib
import importlib
from importlib.metadata import version
import io
import json
import os
from pathlib import Path
import pstats
import secrets
import socket
import sqlite3
import statistics
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def seed_database(path,count,password):
    from werkzeug.security import generate_password_hash
    stamp='2026-12-01T00:00:00+00:00'
    connection=sqlite3.connect(path)
    connection.executescript((ROOT/'common/schema.sql').read_text())
    connection.execute('INSERT INTO users(id,full_name,username,email,password_hash,department,role,created_date) VALUES(1,?,?,?,?,?,?,?)',
        ('Profiling Administrator','profileadmin','profileadmin@example.test',generate_password_hash(password),
         'Lab','Security Administrator',stamp))
    connection.executemany('INSERT INTO users(id,full_name,username,email,password_hash,department,role,created_date) VALUES(?,?,?,?,?,?,?,?)',
        ((i,f'Fixture User {i}',f'fixture{i}',f'fixture{i}@example.test','not-a-login-hash',
          'Lab','Regular Employee/User',stamp) for i in range(2,count+1)))
    connection.executemany('INSERT INTO assets VALUES(?,?,?,?,?,?,?,?,?,?)',
        ((i,f'Profile asset {i}','Server',f'192.0.2.{i%254+1}','Linux',1,'Lab','Local','High','Active') for i in range(1,count+1)))
    connection.executemany('INSERT INTO threats VALUES(?,?,?,?,?,?,?)',
        ((i,'Domain',f'indicator-{i}.example.test','Controlled profiling indicator','High','Local fixture',stamp) for i in range(1,count+1)))
    connection.executemany('INSERT INTO vulnerabilities VALUES(?,?,?,?,?,?,?,?,?,?,?)',
        ((i,f'Finding {i}','Controlled profiling finding',f'CVE-2026-{10000+i}',8.0,'High',i,'Local fixture','Open',stamp,None) for i in range(1,count+1)))
    connection.executemany('INSERT INTO incidents VALUES(?,?,?,?,?,?,?,?,?,?,?)',
        ((i,f'Incident {i}','Controlled fixture','Malware','High',1,i,None,'Open',stamp,None) for i in range(1,count+1)))
    connection.executemany('INSERT INTO logs VALUES(?,?,?,?,?,?,?)',
        ((i,1,'profile_fixture','Controlled fixture',stamp,'Information','assets') for i in range(1,count+1)))
    connection.executemany('INSERT INTO notifications VALUES(?,?,?,?,?,?,?,?,?)',
        ((i,1,f'Notification {i}','Controlled fixture','System Alert','High','Unread',stamp,None) for i in range(1,count+1)))
    connection.execute('INSERT INTO playbooks VALUES(1,?,?,?,?,?,?)',
        ('Profile playbook','Controlled fixture','Malware','High',1,stamp))
    connection.executemany('INSERT INTO response_actions VALUES(?,?,?,?,?,?,?)',
        ((i,1,f'Action {i}',i,'Pending',1,None) for i in range(1,count+1)))
    connection.executemany('INSERT INTO action_history VALUES(?,?,?,?,?,?)',
        ((i,i,'Pending',1,1,stamp) for i in range(1,count+1)))
    connection.commit()
    assert connection.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    assert not connection.execute('PRAGMA foreign_key_check').fetchall()
    connection.close()


def main():
    from common import runtime as rt
    from line_profiler import LineProfiler
    from memory_profiler import memory_usage
    import requests

    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('service',choices=rt.SERVICE_PARTS)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--records',type=int,default=5000)
    parser.add_argument('--repeats',type=int,default=5)
    parser.add_argument('--trials',type=int,default=5)
    args=parser.parse_args()
    if min(args.records,args.repeats,args.trials)<1:parser.error('Workload sizes must be positive')
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
    database=out/'fixture.sqlite'
    if database.exists():parser.error('Choose a new output directory; existing measurements are preserved')
    password=secrets.token_urlsafe(24)
    # Seed a disposable fixture; profiling never uses the demonstration database.
    seed_database(database,args.records,password)
    environment=os.environ.copy()
    environment['PROJECT_DB']=str(database)
    environment['SERVICE_SECRET']=secrets.token_hex(32)
    dependencies={'users','logs'}
    if args.service=='reports':dependencies.update(('assets','incidents','threats','vulnerabilities'))
    ports={}
    reservations=[]
    for service in sorted(dependencies):
        sock=socket.socket();sock.bind(('127.0.0.1',0));reservations.append(sock)
        ports[service]=sock.getsockname()[1]
        environment[service.upper()+'_BASE_URL']=f'http://127.0.0.1:{ports[service]}'
    for sock in reservations:sock.close()
    for key,value in environment.items():
        if key in ('PROJECT_DB','SERVICE_SECRET') or key.endswith('_BASE_URL'):os.environ[key]=value
    children=[];streams=[]
    try:
        for service,port in ports.items():
            log=(out/(service+'-dependency.log')).open('w',encoding='utf-8');streams.append(log)
            child=subprocess.Popen([sys.executable,'-m','common.serve',service,'--port',str(port)],
                cwd=ROOT,env=environment,stdout=log,stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
            children.append(child)
        deadline=time.monotonic()+45
        for service,port in ports.items():
            while True:
                if any(c.poll() is not None for c in children):raise RuntimeError('A real dependency exited; inspect its saved log')
                try:
                    with socket.create_connection(('127.0.0.1',port),timeout=.2):break
                except OSError:
                    if time.monotonic()>deadline:raise RuntimeError('Dependency startup timed out')
                    time.sleep(.1)
        login=requests.post(rt.url('users','/users/login'),
            json={'username':'profileadmin','password':password},timeout=15)
        if login.status_code!=200:raise RuntimeError('Real password login failed: '+login.text)
        token=login.json()['data']['token']
        factory=importlib.import_module(rt.SERVICE_PARTS[args.service]+'.app').create_app
        app=factory(args.service);client=app.test_client()
        path={'reports':'/reports/summary','playbooks':'/playbooks/1',
              'notifications':'/notifications/user/1'}.get(args.service,'/'+args.service)
        endpoint=rt.prefix(rt.SERVICE_PARTS[args.service])+path

        def workload():
            total=0
            for _ in range(args.repeats):
                response=client.get(endpoint,headers={'Authorization':'Bearer '+token})
                if response.status_code!=200:raise RuntimeError(f'Workload failed: {response.status_code} {response.text}')
                total+=len(response.data);response.close()
            return total

        workload()  # Warm-up is excluded from timed trials.
        trials=[]
        for _ in range(args.trials):
            start=time.perf_counter();response_bytes=workload();trials.append(time.perf_counter()-start)
        # Run instrumented passes separately so profiler overhead is not timed.
        cpu=cProfile.Profile();cpu.runcall(workload);cpu.dump_stats(str(out/'cpu.prof'))
        text=io.StringIO();pstats.Stats(cpu,stream=text).strip_dirs().sort_stats('cumulative').print_stats(40)
        (out/'cpu.txt').write_text(text.getvalue(),encoding='utf-8')
        # Profile the real view function, not a replacement sample implementation.
        import inspect
        view=app.view_functions[app.url_map.bind('localhost').match(endpoint,method='GET')[0]]
        lines=LineProfiler(inspect.unwrap(view))
        if args.service in ('users','logs','notifications'):
            module=importlib.import_module('part2.'+args.service)
            method={'users':module.UserService.list_users if args.service=='users' else None,
                    'logs':module.LogService.list if args.service=='logs' else None,
                    'notifications':module.NotificationService.list_for_user if args.service=='notifications' else None}[args.service]
            lines.add_function(method)
        if hasattr(rt,'rows_as_dicts'):lines.add_function(rt.rows_as_dicts)
        lines.runcall(workload);lines.dump_stats(str(out/'lines.lprof'))
        text=io.StringIO();lines.print_stats(stream=text)
        (out/'lines.txt').write_text(text.getvalue(),encoding='utf-8')
        # Sample foreground service/harness RSS, excluding dependency processes.
        memory,returned=memory_usage((workload,(),{}),interval=.01,retval=True,max_iterations=1)
        (out/'memory.json').write_text(json.dumps({'unit':'MiB','samples':memory,
            'minimum':min(memory),'peak':max(memory),'increase':max(memory)-min(memory)},indent=2))
        source_files=[ROOT/'common/runtime.py',ROOT/rt.SERVICE_PARTS[args.service]/'app.py']
        if args.service in ('incidents','reports','playbooks'):source_files.append(ROOT/'part3'/(args.service+'.py'))
        if args.service in ('users','logs','notifications'):source_files.append(ROOT/'part2'/(args.service+'.py'))
        report={'service':args.service,'owner':rt.CONFIG['owners'][rt.SERVICE_PARTS[args.service]],
            'date_utc':datetime.now(timezone.utc).isoformat(),'python':sys.version,
            'records_per_fixture_table':args.records,'requests_per_trial':args.repeats,'trials_seconds':trials,
            'median_seconds':statistics.median(trials),'response_bytes_per_trial':response_bytes,
            'memory_peak_mib':max(memory),'memory_increase_mib':max(memory)-min(memory),
            'endpoint':endpoint,'dependencies':'Separate real HTTP service processes; real password login',
            'memory_scope':'Foreground target service/harness RSS; dependency child processes excluded',
            'workload_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'source_sha256':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in source_files},
            'tools':{name:version(name) for name in ('Flask','requests','line-profiler','memory-profiler')}}
        (out/'measurements.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps({k:report[k] for k in ('service','records_per_fixture_table','median_seconds','memory_peak_mib','memory_increase_mib')},indent=2))
    finally:
        for child in children:
            child.terminate()
        for child in children:
            try:child.wait(timeout=5)
            except subprocess.TimeoutExpired:child.kill();child.wait()
        for stream in streams:stream.close()


if __name__=='__main__':main()
