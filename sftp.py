from pathlib import Path
import paramiko
import sys
import paramiko.ecdsakey
import libs.accountCredentials as accountCredentials


# Version 2025.06.12.1 -> 1. Added functionality to allow the desitincation (Local Path) to be specified.
#                         2. Added version number variable.
# Version 2025.12.02.1 -> Moved CONFIG_FILE to GLOBAL at top.
# Version 2026.12.22.1 -> Added put_remote_file() function
# Version 2026.01.05.1 -> Converted to use accountCredentials lib
# Version 2026.01.06.1 -> Added ability to get file in batch.
# Version 2026.03.25.1 -> Added _ascii_conversion() to support ascii transfers
# Version 2026.05.19.1 -> Added better error handling and return error to calling function.
#                         Converted from os to pathlib
#                         Converted to a class
#                         Create local files direcotry if they don't exist.

VERSION = "2026.05.19.1"


class SftpClient:

    ###########################################################################
    ###########################################################################     
    def __init__(self, connection_id: str):
        self.connection_id = connection_id


    ###########################################################################
    ###########################################################################    
    def _connect(self) -> paramiko.client.SSHClient | None:
        cred = accountCredentials.get_credentials(self.connection_id)

        if not cred:
            sys.exit('You got no cred...')

        url = cred.get("connection_str")
        port = cred.get("port")
        username = cred.get("username")
        key_file = cred.get("key_file")

        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        try:
            private_key = paramiko.ECDSAKey.from_private_key_file(key_file)
            client.connect(url, port, username, pkey=private_key)
            print(f"Connected to {url}")
            return client
        except Exception as e:
            print(f"Failed to connect to {url}...")
            print(e)
            return None


    ###########################################################################
    ###########################################################################  
    def _ascii_conversion(self, full_file_path: str, convert_to: str):
        windows_line_ending = b'\r\n'
        unix_line_ending = b'\n'

        with open(full_file_path, 'rb') as f1:
            content = f1.read()
            if convert_to == 'UNIX':
                content = content.replace(windows_line_ending, unix_line_ending)
            elif convert_to == 'WIN':
                content = content.replace(unix_line_ending, windows_line_ending)

        with open(full_file_path, 'wb') as f2:
            f2.write(content)


    ###########################################################################
    ###########################################################################  
    def _detect_os(self, ssh_client) -> str | None:
        stdin, stdout, stderr = ssh_client.exec_command('uname')
        output = stdout.read().decode().strip()
        if output:
            return "UNIX"

        stdin, stdout, stderr = ssh_client.exec_command('ver')
        output = stdout.read().decode().strip()
        if output:
            return "WIN"

        return None


    ###########################################################################
    ###########################################################################  
    def get_remote_file_batch(self, transfers: list, ascii_mode: bool = False) -> str:
        if len(transfers) < 1:
            return 'sftp.get_remote_file_batch -> Nothing to transfer...'

        ssh = self._connect()
        if ssh is None:
            return f'sftp.get_remote_file_batch -> Failed to connect using connection_id {self.connection_id}'

        try:
            sftp = ssh.open_sftp()
        except Exception as e:
            return f'sftp.get_remote_file_batch -> {e}'


        errors = str()

        try:
            for item in transfers:
                remote_path = item.get("remote_path")
                remote_filename = item.get("remote_filename")
                local_path = item.get("local_path")
                local_filename = item.get("local_filename")

                if not remote_path or not remote_filename or not local_path or not local_filename:
                    print(f'Warning: sftp.get_remote_file_batch skipping invalid transfer item: {item}')
                    continue

                try:
                    sftp.chdir(remote_path)
                    local_file_path = Path(local_path) / local_filename
                    local_file_path.parent.mkdir(parents=True, exist_ok=True)
                    sftp.get(remote_filename, localpath=str(local_file_path))

                    if ascii_mode:
                        os_type = 'WIN'
                        print(
                            f'Info: sftp -> get_remote_file_batch: Get -> Ascii Mode, OS Type = {os_type} File = [ {local_file_path} ]'
                        )
                        self._ascii_conversion(str(local_file_path), os_type)
                except Exception as e:
                    print(f"{'*'*80}\nError: sftp -> get_remote_file_batch: Get Operation Failed... value = [ {item} ]")
                    print('SFTP Error message->  ', e, f"\n{'*'*80}")
                    errors += f'sftp.get_remote_file_batch -> {e} \n(local: {str(local_file_path)}) \n(remote: {remote_path}) \n'
        finally:
            ssh.close()

        return errors if errors else 'SUCCESS'
     
        
    ###########################################################################
    ###########################################################################  
    def get_remote_file(self, remote_file_path: str, remote_file_name: str, local_file_path: str, local_file_name: str, ascii_mode: bool = False) -> str:
        files = [
            {
                "remote_path": remote_file_path,
                "remote_filename": remote_file_name,
                "local_path": local_file_path,
                "local_filename": local_file_name,
            }
        ]
        return self.get_remote_file_batch(transfers=files, ascii_mode=ascii_mode)


    ###########################################################################
    ###########################################################################  
    def put_remote_file(self, remote_file_path: str, remote_file_name: str, local_file_path: str, local_file_name: str, ascii_mode: bool = False) -> str:
        ssh = self._connect()
        if ssh is None:
            return f'sftp.put_remote_file -> Failed to connect using connection_id {self.connection_id}'

        try:
            sftp = ssh.open_sftp()

            if ascii_mode:
                full_file_path = Path(local_file_path) / local_file_name
                os_type = self._detect_os(ssh)
                print(f'Put -> Ascii Mode, OS Type = {os_type}')
                self._ascii_conversion(str(full_file_path), os_type)

            sftp.chdir(remote_file_path)
            local_path = Path(local_file_path) / local_file_name
            local_path.parent.mkdir(parents=True, exist_ok=True)
            sftp.put(remotepath=remote_file_name, localpath=str(local_path))
        except Exception as e:
            print("sftp.put_remote_file()", e)
            return f'sftp.put_remote_file -> {e}'
        finally: 
            ssh.close()

        return 'SUCCESS'