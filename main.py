import asyncio
import time
import urllib3
import ssl
import uvloop
import requests
import httpx
import aiohttp

FULL_URL = "https://postman-echo.com/get"
RUN_WARM_UP = True
ENABLE_LOGS = False
MAX_RUNS = 5

def log(msg: str):
    if ENABLE_LOGS:
        print(msg)

async def do_stuff(param):
    log(f"Starting to do stuff for {param}")
    await asyncio.sleep(param)
    log(f"Done stuff {param}")
    return param

def smain():
    pool = urllib3.PoolManager()
    session_requests: requests.Session = requests.Session()
    session_httpx: httpx.Client = httpx.Client()
    
    log("Starting with requests")
    start_requests = time.perf_counter()
    for i in range(1, 1001):
        session_requests.get(f"{FULL_URL}/{i}")
    end_requests = time.perf_counter() - start_requests
    log("Done with requests")
    

    log("Starting with urllib3")
    start_urllib3 = time.perf_counter()
    for i in range(1, 1001):
        pool.request("GET", f"{FULL_URL}/{i}")
    end_urllib3 = time.perf_counter() - start_urllib3
    log("Done with urllib3")
    

    log("Starting with httpx")
    start_httpx = time.perf_counter()
    for i in range(1, 1001):
        session_httpx.get(f"{FULL_URL}/{i}")
    end_httpx = time.perf_counter() - start_httpx
    log("Done with httpx")

    print(f"Total time taken (requests): {end_requests:.2f} seconds")
    print(f"Total time taken (urllib3): {end_urllib3:.2f} seconds")
    print(f"Total time taken (httpx): {end_httpx:.2f} seconds")


async def fetch_aiohttp(session: aiohttp.ClientSession, link: str):
    async with session.get(link) as resp:
        await resp.text()

async def fetch_httpx(client: httpx.AsyncClient, link: str):
    # log(f"Sending request to - {link}")
    # resp = await client.get(link)
    await client.get(link)
    # log(f"Response received from - {link} - {resp.content.decode("utf-8")}")


async def amain_aiohttp():
    start = None
    end = None
    async with aiohttp.ClientSession() as session:
        if RUN_WARM_UP:
            log("Running warm-up request for aiohttp...")
            await session.get(FULL_URL)
            log("Finished warm-up request for aiohttp!")

        log("Creating tasks for aiohttp...")
        tasks: list[asyncio.Task] = []
        for i in range(1, 1001):
            tasks.append(asyncio.create_task(fetch_aiohttp(session, f"{FULL_URL}/{i}")))
        log("Done creating tasks for aiohttp!")
        
        log("Starting test for aiohttp...")
        start = time.perf_counter()
        await asyncio.gather(*tasks)
        end = time.perf_counter() - start
        log("Finished test for aiohttp!")
    
    return end


async def amain_httpx():
    start = None
    end = None
    # context = ssl.create_default_context()
    # async with httpx.AsyncClient(timeout=60, verify=context) as client:
    async with httpx.AsyncClient(timeout=60) as client:
        if RUN_WARM_UP:
            log("Running warm-up request for httpx...")
            await client.get(FULL_URL)
            log("Finished warm-up request for httpx!")
        
        log("Creating tasks for httpx...")
        tasks: list[asyncio.Task] = []
        for i in range(1, 1001):
            tasks.append(asyncio.create_task(client.get(f"{FULL_URL}/{i}")))
        log("Done creating tasks for httpx!")
        
        log("Starting test for httpx...")
        start = time.perf_counter()
        await asyncio.gather(*tasks)
        end = time.perf_counter() - start
        log("Finished test for httpx!")
    
    return end


async def amain(results: list):

    task_aiohttp = asyncio.create_task(amain_aiohttp())
    result_aiohttp = await task_aiohttp
    results.append(("aiohttp", result_aiohttp))

    task_httpx = asyncio.create_task(amain_httpx())
    result_httpx = await task_httpx
    results.append(("httpx", result_httpx))


async def amain_tests():
    event_loop = asyncio.get_event_loop()
    
    cor_1 = do_stuff(1)
    cor_2 = do_stuff(2)

    # task_1 = asyncio.create_task(cor_1)
    # task_2 = asyncio.create_task(cor_2)
    

    # result_1 = await task_1
    # result_2 = await task_2


    # log(f"Finished coroutine {result_1}")
    # log(f"Finished coroutine {result_2}")
    

    results = await asyncio.gather(*[cor_1, cor_2])

    for res in results:
        log(f"Finished coroutine {res}")


def print_results(all_results: dict[str, dict[str, list[tuple[int, list[tuple[str, float]]]]]]) -> None:
    for ev_pack, result_dict in all_results.items():
        title_head = f" {ev_pack} "
        header_text: str = ""
        header_text_len: int = 0 # will be recalculated later
        footer_text_len: int = 0  # will be recalculated later
        fillchar = "-"
        longest_text_len = 40
        longest_fw_len = 0
        longest_run = 0.00
        max_t_1_len = 0
        time_s_pad = 3 + 1 # the plus one is the period
        time_ms_sigfig = 2
        t_2_len_fmt = 7 # default, is calculated later
        padding = 16 # default, is calculated later
        sep_char = "|"
        barrier = "|"
        tab = 4
        th_ch_1 = "Async Library"
        
        def create_header():
            return f"{barrier:<2}{th_ch_1.ljust(padding)}{sep_char.rjust(tab)}" + sep_char.join([f" Run {rn} ".center(t_2_len_fmt) for rn in range(1, MAX_RUNS + 1)]) + barrier
        
        for pp_lib, pp_all_results in result_dict.items():
            for _, pp_results in pp_all_results:
                for _, t in pp_results:
                    longest_fw_len = len(pp_lib) if len(pp_lib) > longest_fw_len else longest_fw_len
                    longest_run = t if t > longest_run else longest_run

        padding = longest_fw_len + tab if longest_fw_len > len(th_ch_1) else len(th_ch_1) + tab
        
        max_t_1_len = len("Total time taken ():") + longest_fw_len

        time_s_pad = len(str(longest_run).split(".")[0]) + 1 # the plus one is the period
        t_2_len_fmt = time_s_pad + time_ms_sigfig

        print(title_head.center(len(create_header()), "="))
        for lib, all_runs_results in result_dict.items():
            for run_num, results in all_runs_results:
                run = f" Run {run_num} "
                result_texts = []
                
                # for lib, duration in results:
                #     just_amt = max_t_1_len
                #     t_1 = f"Total time taken ({lib}):".ljust(just_amt)
                #     t_2 = f" {duration:>{padding}.{time_ms_sigfig}f}"
                #     t_3 = " seconds"
                #     text = f"{t_1}{t_2}{t_3}"
                #     result_texts.append(text)
                #     longest_text_len = len(text) if len(text) > longest_text_len else longest_text_len
                
                # print(f"{run}".center(longest_text_len, fillchar))
                # for result_text in result_texts:
                #     print(result_text)
                # print(longest_text_len * fillchar)
                
                for lib, duration in results:
                    just_amt = max_t_1_len
                    t_1 = f"Total time taken ({lib}):".ljust(just_amt)
                    t_2 = f" {duration:>{t_2_len_fmt}.{time_ms_sigfig}f}"
                    t_3 = " seconds"
                    text = f"{t_1}{t_2}{t_3}"
                    result_texts.append(text)
                    longest_text_len = len(text) if len(text) > longest_text_len else longest_text_len
                
                print(f"{run}".center(longest_text_len, fillchar))
                for result_text in result_texts:
                    print(result_text)
                print(longest_text_len * fillchar)
        print(title_head.center(len(create_header()), "="))
        print(create_header())

if __name__ == "__main__":
    log(f"__name__ is {__name__}")
    # smain()
    # all_results: dict[str, list[tuple[int, list[list[tuple[str, str]]]]]] = {}
    all_results: dict[str, dict[str, list[tuple[int, list[tuple[str, float]]]]]] = {}
    for i in range(1, MAX_RUNS + 1):
        results: list[tuple[str, float]] = []

        # results = [("aiohttp", 44.46356), ("httpx", 82.58261)] # for debugging results printer
        asyncio.run(amain(results))
        all_results.setdefault("asyncio", {}).setdefault(results[0][0], []).append((i, results.copy()))

        results.clear()
        
        # results = [("aiohttp", 22.46356), ("httpx", 52.58261)] # for debugging results printer
        uvloop.run(amain(results))
        all_results.setdefault("uvloop", {}).setdefault(results[0][0], []).append((i, results.copy()))
    print_results(all_results)
