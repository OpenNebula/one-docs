---
title: "Using Hooks"
date: "2025-02-17"
description:
categories:
pageintoc: "289"
tags:
weight: "9"
---

<a id="hooks"></a>

<!--# Using Hooks -->

The Hook subsystem enables the execution of custom scripts tied to a change in state in a particular resource or API call. This opens a wide area of automation for system administrators to tailor their cloud infrastructures. It also features a logging mechanism that allows a convenient way to query the execution history or to retry the execution of a given hook.

## Overview

The hook subsystem has two main components:

- **Hook Manager Driver**: it receives information about every event triggered by the OpenNebula service and publishes it to an event queue. Custom components can also use this queue to subscribe to OpenNebula events, [more information here]({{% relref "#hook-manager-events" %}}).
- **Hook Execution Manager** (HEM): it registers itself to the events that trigger the hooks defined in the system. When an event is received it takes care of executing the corresponding hook command.

{{< image path="/images/hooks-subsystem-architecture.svg" alt="Hook Subsystem" align="center" width="70%" mb="20px" border="false" >}}

Both components are started together with the OpenNebula service. Note that, provided the network communication is secure, you can grant network access to the event queue and hence deploy HEM in a different server.

## Configuration

### Hook Manager

Hook Manager configuration is set in the `HM_MAD` section in `/etc/one/oned.conf`. The configuration attributes are described below:

| Parameter   | Description                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
|-------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Executable  | Path of the hook driver executable, can be an absolute path or relative to $ONE_LOCATION/lib/mads (or /usr/lib/one/mads/ if OpenNebula was installed in /)                                                                                                                                                                                                                                                                                                                                                                                      |
| Arguments   | Arguments for the driver executable, the following values are supported:<br/><br/>- `--publisher-port`, `-p`: The port where the Hook Manager will publish the events reported by oned.<br/>- `--logger-port`,    `-l`: The port where the Hook Manager will receive information about hook executions.<br/>- `--hwm`,            `-h`: The HWM value for the publisher socket, more information can be found [here](http://zguide.zeromq.org/page:all#High-Water-Marks).<br/>- `--bind`,           `-b`: Address to bind the publisher socket. |

### Hook Execution Manager

Hook Execution Manager configuration is set in `/etc/one/onehem-server.conf`:

| Parameter             | Description                                                                                                                                     |
|-----------------------|-------------------------------------------------------------------------------------------------------------------------------------------------|
| debug_level           | Set the log debug level shown in `/var/log/one/onehem.log`                                                                                      |
| hook_base_path        | Base location to look for hook scripts when commands use a relative path (default value `/var/lib/one/remotes/hooks`)                           |
| remote_hook_base_path | Base location to look for hook scripts when commands use a relative path and `REMOTE="yes"` is specified (default value `'/var/lib/one-remotes/hooks'`) |
| subscriber_endpoint   | To subscribe for OpenNebula events, must match those in `HM_MAD` section of `oned.conf`.                                                        |
| replier_endpoint      | To send hook execution results (reply to events) to oned, it must match those in `HM_MAD` section of `oned.conf`.                               |
| concurrency           | Number of hooks executed simultaneously.                                                                                                        |

### Hook Log

You can check the execution results of a hook using the hook log. The hook log stores a record for each execution including the standard output and error of the command, as well as the arguments used. This information is used to retry the execution of a given record.

The number of execution log records stored in the database for each hook can be configured in oned.conf. For example, to keep only the last 10 execution records of each hook use `LOG_RETENTION = 10`. This value can be tuned taking into account the number of hooks and how many times hooks are executed:

```default
HOOK_LOG_CONF = [
    LOG_RETENTION = 10 ]
```

## Hook Types

There are two types of hooks: **API hooks** (triggered on API calls) and **State hooks** (triggered on state change). The main attributes for both types are described in the table below:

| Option          | Mandatory | Description                                                                              |
|-----------------|----------|-------------------------------------------------------------------------------------------|
| NAME            | YES      | The name of the hook.                                                                     |
| COMMAND         | YES      | The command that will be executed when hook is triggered. Typically a path to a script.   |
| ARGUMENTS       | NO       | The arguments that will be passed to the script when the hook is triggered.               |
| ARGUMENTS_STDIN | NO       | If `yes` the ARGUMENTS will be passed through STDIN instead of as command line arguments. |
| TYPE            | YES      | The hook type either `api` or `state`.                                                    |
| TIMEOUT         | NO       | Hook execution timeout. If not used the timeout is infinite.                              |

<a id="api-hooks"></a>

### API Hooks

The API hooks are triggered after the execution of an API call. The specific attributes for API hooks are listed below:

| Option   | Mandatory   | Description                                                                                                     |
|----------|-------------|-----------------------------------------------------------------------------------------------------------------|
| CALL     | YES         | The API call which triggers the hook. For more info about API calls please check [XML-RPC API section.]({{% relref "api#api" %}}) |

For API hooks, the `$API` keyword can be used in the `ARGUMENTS` attribute to get the information about the API call. If `$API` is used, a base64-encoded XML document containing the API call arguments and result will be passed to the hook command. The schema of the XML is [defined here](https://github.com/OpenNebula/one/blob/master/share/doc/xsd/api_info.xsd).

{{< alert title="Note" type="info" >}}
If the API method defined in `CALL` is an `allocate` or `delete`, the `$API` document will also include the template of the corresponding resource.{{< /alert >}} 

The following example defines an API hook that executes the command `/var/lib/one/remotes/hooks/log_new_user.rb` whenever a new user is created:

```default
NAME      = hook-API
TYPE      = api
COMMAND   = "log_new_user.rb"
ARGUMENTS = $API
CALL      = "one.user.allocate"
ARGUMENTS_STDIN = yes
```

<a id="state-hooks"></a>

### State Hooks

State hooks run when a Host, Virtual Machine, Image, or Virtual Network enters the configured state. Use the following attributes to define a state hook.

| Option    | Mandatory   | Description                                                                                                                                                             |
|-----------|-------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| RESOURCE  | YES         | Resource type. Use `HOST` for a Host, `VM` for a Virtual Machine, `IMAGE` for an Image, or `NET` for a Virtual Network.                                                   |
| REMOTE    | NO          | Set to `yes` to run a Host hook on the Host that triggers it or a Virtual Machine hook on the Host running the Virtual Machine. Applies to `HOST` and `VM` hooks.          |
| STATE     | YES         | The state that triggers the hook.                                                                                                                                       |
| LCM_STATE | YES         | The LCM state that triggers the hook (Only for VM hooks)                                                                                                                |
| ON        | YES         | For `RESOURCE=VM`, shortcut to define common `STATE`/`LCM_STATE` pairs. Supported values are: PROLOG, RUNNING, SHUTDOWN, STOP, DONE, UNKNOWN, CUSTOM                    |

{{< alert title="Warning" type="warning" >}}
Note that `ON` is mandatory for VM hooks, use `ON=CUSTOM` with `STATE` and `LCM_STATE` to define hooks on specific state transitions.{{< /alert >}} 

For State hooks, `$TEMPLATE` can be used in the `ARGUMENTS` attribute to get the template (in XML format, base64 encoded) of the resource which triggered the hook. The XSD schema files for the XML document of each object are available [here](https://github.com/OpenNebula/one/tree/master/share/doc/xsd)

The following examples define two State hooks for VMs, Hosts, and images:

```default
# VM
NAME = hook-vm
TYPE = state
COMMAND = new_vm.rb
ARGUMENTS = $TEMPLATE
ON = PROLOG
RESOURCE = VM

# HOST
NAME = hook-host
TYPE = state
COMMAND = host-disabled.rb
STATE = DISABLED
RESOURCE = HOST
REMOTE = yes

# IMAGE
NAME = hook-image
TYPE = state
COMMAND = image-ready.rb
STATE = READY
RESOURCE = IMAGE
```

{{< alert title="Note" type="info" >}}
Check each resource guide for info about [Image states]({{% relref "../../../product/virtual_machines_operation/virtual_machines/images#images-states" %}}), [VM states]({{% relref "../../../product/operation_references/configuration_references/vm_states#vm-states" %}}) and [Host states]({{% relref "../../../product/operation_references/configuration_references/host_states#host-states" %}}){{< /alert >}} 

<a id="managing-hooks-in-sunstone"></a>

## Managing Hooks

Use Sunstone or the `onehook` command to manage hooks and inspect their execution history.

### List Hooks

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone" %}}

In the [Admin view]({{% relref "product/control_plane_configuration/graphical_user_interface/fireedge_sunstone.md#fireedge-sunstone-admin-view" %}}), open **System -> Hooks** to create and manage hooks and inspect their execution history. The list shows each hook's trigger and its latest execution result, when available.

{{< image
  path="/images/sunstone/hooks/light/hooks-overview.jpg"
  pathDark="/images/sunstone/hooks/dark/hooks-overview.jpg"
  alt="The Hooks list in Sunstone showing hook triggers, latest execution results, and the Create hook button" align="center" width="90%" mb="20px"
>}}

{{% /tab %}}

{{% tab header="CLI" %}}

To list hooks, run:

```shell
onehook list
```

To inspect a hook's settings and retained execution history, use its ID:

```shell
onehook show <HOOK_ID>
```

{{% /tab %}}

{{< /tabpane >}}

<a id="creating-hooks"></a>

### Create a Hook

Before you create a hook, make sure the command is available or the script exists and is executable where the hook will run. Use an absolute path or a path relative to the hook directory for that location. See the [Hook Execution Manager configuration]({{% relref "#hook-execution-manager" %}}) for the default directories.

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone" %}}

1. Click **Create hook**.
2. In **Trigger**, enter a **Name** and select a **Hook type**.

   - For **API call**, select the **API method** that triggers the hook.

     {{< image
       path="/images/sunstone/hooks/create/light/api-trigger.jpg"
       pathDark="/images/sunstone/hooks/create/dark/api-trigger.jpg"
       alt="Trigger step with API call selected and one.vm.allocate as the API method"
       align="center" width="90%" mb="20px"
     >}}

   - For **State change**, select a **Resource type** and the **Event** that triggers the hook. For a Virtual Machine, you can select a predefined event or choose **Custom** to set **State** and **LCM state**.

     {{< image
       path="/images/sunstone/hooks/create/light/state-trigger.jpg"
       pathDark="/images/sunstone/hooks/create/dark/state-trigger.jpg"
       alt="Trigger step with State change selected and Running as the virtual machine event"
       align="center" width="90%" mb="20px"
     >}}

   Click **Next**.

3. In **Execution**, enter the **Command or script path**. In the optional **Arguments** field, use [`$API`]({{% relref "#api-hooks" %}}) to pass API call details for an API hook or [`$TEMPLATE`]({{% relref "#state-hooks" %}}) to pass the resource template for a state hook. For Virtual Machine or Host state hooks, use **Execution location** to choose between the **Hook execution server** and the Host associated with the event.

   To change how the script receives its arguments, open **Advanced settings**. **Command line** passes them as command arguments. **Standard input** lets the script read them from standard input. To limit how long the command can run, enter a positive whole number of seconds in **Timeout**. Leave it empty to run without a timeout. Click **Next**.

   {{< image
     path="/images/sunstone/hooks/create/light/advanced-settings.jpg"
     pathDark="/images/sunstone/hooks/create/dark/advanced-settings-first-pass.jpg"
     alt="Execution step showing the execution location, argument delivery options, and timeout"
     align="center" width="90%" mb="20px"
   >}}

4. In **Review**, check the trigger and execution settings. Use **Edit trigger** or **Edit execution** to make corrections.

   {{< image
     path="/images/sunstone/hooks/create/light/review.jpg"
     pathDark="/images/sunstone/hooks/create/dark/review.jpg"
     alt="Review step showing the trigger and execution settings, View template, and Finish"
     align="center" width="90%" mb="20px"
   >}}

   To inspect the configuration before submitting it, click **View template**. Use **Copy template** to copy it if needed, then click **Close** to return to **Review**.

   {{< image
     path="/images/sunstone/hooks/create/light/template-preview.jpg"
     pathDark="/images/sunstone/hooks/create/dark/template-preview.jpg"
     alt="Read-only Hook template dialog with Close and Copy template buttons"
     align="center" width="90%" mb="20px"
   >}}

5. Click **Finish**. Sunstone returns to the Hooks list. The new hook can run when a matching event occurs.

{{% /tab %}}

{{% tab header="CLI" %}}

1. Save a hook configuration to a file such as `hook.tmpl`. Use the attributes and examples in [Hook Types]({{% relref "#hook-types" %}}). For example, the following configuration runs `vm-pending.rb` each time a Virtual Machine enters the `PENDING` state with `LCM_STATE=LCM_INIT`.

   ```default
   NAME      = "hook-vm-pending"
   TYPE      = "state"
   RESOURCE  = "VM"
   ON        = "CUSTOM"
   STATE     = "PENDING"
   LCM_STATE = "LCM_INIT"
   COMMAND   = "vm-pending.rb"
   ARGUMENTS = "$TEMPLATE pending"
   ```

2. Create the hook from the file. The command returns the ID of the new hook.

   ```shell
   onehook create hook.tmpl
   ```

{{% /tab %}}

{{< /tabpane >}}

### Manage an Existing Hook

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone" %}}

In **System -> Hooks**, select a hook to open its details. Use **Info** to check its trigger and execution settings. To copy the saved configuration, open **Template** and click **Copy template**.

**Edit a Hook**

Click **Edit** in the details toolbar. In **Update hook**, change the event or API method in **Trigger**, or open **Execution** to change how the hook runs. The **Hook type** and, for state hooks, the **Resource type** are fixed after creation. Click **Save** to apply your changes and return to the Hooks list.

{{< image
  path="/images/sunstone/hooks/manage/light/edit.jpg"
  pathDark="/images/sunstone/hooks/manage/dark/edit.jpg"
  alt="Update hook form showing the editable Event field and the Save button"
  align="center" width="90%" mb="20px"
>}}

**Rename a Hook**

Click the pencil icon (**Click to rename**) next to the name in the details header. Enter the new name and press **Enter** to save it. Press **Esc** to cancel while editing. The hook keeps its ID and execution history.

{{< image
  path="/images/sunstone/hooks/manage/light/rename.jpg"
  pathDark="/images/sunstone/hooks/manage/dark/rename.jpg"
  alt="Hook details with the name field active next to the pencil icon"
  align="center" width="90%" mb="20px"
>}}

**Lock or Unlock a Hook**

As `oneadmin`, click **Lock** (closed padlock) in the details toolbar, then click **Lock** in the confirmation dialog. You can still inspect the hook and its execution history. Unlock the hook before editing, renaming, or deleting it.

{{< image
  path="/images/sunstone/hooks/manage/light/lock.jpg"
  pathDark="/images/sunstone/hooks/manage/dark/lock.jpg"
  alt="Lock confirmation dialog showing the hook to lock and the Lock button"
  align="center" width="90%" mb="20px"
>}}

To remove the lock, click **Unlock** (open padlock) in the details toolbar, then click **Unlock** in the confirmation dialog.

{{< image
  path="/images/sunstone/hooks/manage/light/unlock.jpg"
  pathDark="/images/sunstone/hooks/manage/dark/unlock.jpg"
  alt="Unlock confirmation dialog showing the locked hook and the Unlock button"
  align="center" width="90%" mb="20px"
>}}

**Delete a Hook**

Click **Delete** (trash icon) in the details toolbar. Check the hook name in the confirmation dialog, then click **Delete hook**. Deletion is permanent. Future matching events stop triggering the hook. A command already running may continue.

{{< image
  path="/images/sunstone/hooks/manage/light/delete.jpg"
  pathDark="/images/sunstone/hooks/manage/dark/delete.jpg"
  alt="Delete hook confirmation dialog showing the hook name and the Delete hook button"
  align="center" width="90%" mb="20px"
>}}

{{% /tab %}}

{{% tab header="CLI" %}}

Use `onehook list` to find the ID of the hook you want to manage. Use `onehook show <HOOK_ID>` to view its saved configuration under `HOOK TEMPLATE`.

**Edit a Hook**

To update the hook from a template file, run:

```shell
onehook update <HOOK_ID> hook.tmpl
```

To edit the current template in an editor, omit the file name.

**Rename a Hook**

To change the name while keeping the hook's ID and execution history, run:

```shell
onehook rename <HOOK_ID> <new_name>
```

**Lock or Unlock a Hook**

As `oneadmin`, use `--all` to apply the same lock as Sunstone. You can still inspect the hook and its execution history.

```shell
onehook lock <HOOK_ID> --all
```

To remove the lock, run:

```shell
onehook unlock <HOOK_ID>
```

**Delete a Hook**

To permanently delete a hook, run:

```shell
onehook delete <HOOK_ID>
```

{{% /tab %}}

{{< /tabpane >}}

<a id="checking-hook-execution"></a>

### Inspect a Hook Execution

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone" %}}

1. In **System -> Hooks**, select the hook and open **Executions**.
2. In the **Execution history** toolbar, click **Filters**. If the history contains a failed execution, **Failed** appears under **Result**. Select it, then click **Apply Filters** to show only failed executions.

   {{< image
     path="/images/sunstone/hooks/executions/light/filtered-history.jpg"
     pathDark="/images/sunstone/hooks/executions/dark/filtered-history.jpg"
     alt="Execution history filtered to show a failed execution with exit code 1"
     align="center" width="90%" mb="20px"
   >}}

3. Click a failed execution in the table to open its details. Check **Exit code** in **Details**. In **Output**, read **Standard output** for any output the command produced and **Standard error** for any errors it reported.

   {{< image
     path="/images/sunstone/hooks/executions/light/failed-execution.jpg"
     pathDark="/images/sunstone/hooks/executions/dark/failed-execution.jpg"
     alt="Failed execution details showing exit code 1, no standard output, and a timeout message under Standard error"
     align="center" width="90%" mb="20px"
   >}}

4. To see the arguments passed to the command, check **Arguments (decoded)**. Click **Copy output** to copy the recorded standard output and standard error together. Click **Close** to return to the history.

{{% /tab %}}

{{% tab header="CLI" %}}

1. To list failed executions for a hook, run the following command and find the execution ID in the `ID` column. The `RC` column shows the exit code.

   ```shell
   onehook log --hook-id <HOOK_ID> --error
   ```

2. To inspect one execution, pass its ID with `--execution`.

   ```shell
   onehook show <HOOK_ID> --execution <EXECUTION_ID>
   ```

3. Check `EXIT CODE`, `EXECUTION STDOUT`, and `EXECUTION STDERR` in the output. The `ARGUMENTS` field shows the arguments passed to the command.

{{% /tab %}}

{{< /tabpane >}}

**No executions** in Sunstone means there are no retained records for the hook. See [Hook Log]({{% relref "#hook-log" %}}) for the retention setting.

### Retrying Hook Executions

Use the CLI to retry a retained execution, regardless of its result. If it failed, check the standard error first and address the cause before retrying.

```shell
onehook retry <HOOK_ID> <EXECUTION_ID>
```

OpenNebula reuses the original execution context, including the arguments and any `$TEMPLATE` or `$API` values. To check the result, run `onehook show <HOOK_ID>` and look for the new record in the execution log.

## Developing Hooks

The first thing you need to decide is the type of hook you are interested in, either API or STATE hooks. Each type of hook is triggered by a different event and requires/provides different runtime information.

In this section you’ll find two simple script hooks (in ruby) for each type. These examples are good starting points for developing custom hooks.

{{< alert title="Warning" type="warning" >}}
Note that the scripts below import some dependencies that need to be installed properly in the Front-end node. As most of the dependencies are OpenNebula dependencies, these can be used by adding the snippet below to your scripts:

```default
ONE_LOCATION = ENV['ONE_LOCATION']

if !ONE_LOCATION
    RUBY_LIB_LOCATION = '/usr/lib/one/ruby'
    GEMS_LOCATION     = '/usr/share/one/gems'
else
    RUBY_LIB_LOCATION = ONE_LOCATION + '/lib/ruby'
    GEMS_LOCATION     = ONE_LOCATION + '/share/gems'
end

if File.directory?(GEMS_LOCATION)
    Gem.use_paths(GEMS_LOCATION)
end

$LOAD_PATH << RUBY_LIB_LOCATION
```{{< /alert >}} 

### API Hook example

This script prints to stdout the result of one.user.create API call and the username of new user.

```ruby
# Hook template
#
# NAME = user-create
# TYPE = api
# COMMAND = "user_create.rb"
# ARGUMENTS = "$API"
# CALL = "one.user.allocate"

#!/usr/bin/ruby

require 'base64'
require 'nokogiri'

#api_info= Nokogiri::XML(Base64::decode64(STDIN.gets.chomp)) for reading from STDIN
api_info = Nokogiri::XML(Base64::decode64(ARGV[0]))

success = api_info.xpath("/CALL_INFO/RESULT").text.to_i == 1
uname   = api_info.xpath('//PARAMETER[TYPE="IN" and POSITION=2]/VALUE').text

if !success
    puts "Failing to create user"
    exit -1
end

puts "User #{uname} successfully created"
```

### State Hook Example (HOST)

This script prints to stdout when a Host is in error state.

```ruby
# Hook template
#
#NAME = host-error
#TYPE = state
#COMMAND = host_error.rb
#ARGUMENTS="$TEMPLATE"
#STATE = ERROR
#RESOURCE = HOST

#!/usr/bin/ruby

require 'base64'
require 'nokogiri'

#host_template = Nokogiri::XML(Base64::decode64(STDIN.gets.chomp)) for reading from STDIN
host_template = Nokogiri::XML(Base64::decode64(ARGV[0]))

host_id = host_template.xpath("//ID").text.to_i

puts "Host #{host_id} is in error state!!"
```

### State Hook Example (VM)

This script prints to stdout when a VM is in prolog state.

```ruby
# Hook template
#
#NAME = vm-prolog
#TYPE = state
#COMMAND = vm_prolog.rb
#ARGUMENTS = $TEMPLATE
#ON = PROLOG
#RESOURCE = VM

#!/usr/bin/ruby

require 'base64'
require 'nokogiri'

#vm_template = Nokogiri::XML(Base64::decode64(STDIN.gets.chomp)) for reading from STDIN
vm_template = Nokogiri::XML(Base64::decode64(ARGV[0]))

vm_id = vm_template.xpath("//ID").text.to_i

puts "VM #{vm_id} is in PROLOG state"
```

### State Hook Example (IMAGE)

This script prints to stdout the ID of an image when it is ready to use.

```ruby
# Hook template
#
# NAME = image-ready
# TYPE = state
# COMMAND = image_ready.rb
# STATE = READY
# RESOURCE = IMAGE
# ARGUMENTS = "$TEMPLATE"

#!/usr/bin/ruby

require 'base64'
require 'nokogiri'

#img_template = Nokogiri::XML(Base64::decode64(STDIN.gets.chomp)) for reading from STDIN
img_template = Nokogiri::XML(Base64::decode64(ARGV[0]))

img_id = img_template.xpath("//ID").text.to_i

puts "Image #{img_id} ready to use!!"
```

<a id="hook-manager-autostart"></a>

### A Complete Example: Autostart Hooks for KVM

OpenNebula creates *transient* KVM domains, i.e., they only exist while the domain is running. Therefore, the KVM autostart feature cannot be activated via *libvirt* configuration. This example shows how to implement VM autostart for the KVM hypervisor in OpenNebula using State hooks.

The hooks track Host reboots and resume VMs allocated to the Host that include the `AUTOSTART` attribute in their template. If `AUTOSTART=yes` the VM will be automatically restarted if it was running before the Host was rebooted, if `AUTOSTART=always` the VM will always be automatically restarted regardless of its previous state. This functionality is implemented by two State hooks: one for the `HOST` and one for the `VM` resource. The code for both hooks can be found in
`/var/lib/one/remotes/hooks/autostart/` folder.

To install the hooks, create a definition file for each one. The `autostart-host.tmpl` definition file for the Host hook will be as follows:

```default
NAME = autostart-host
TYPE = state
COMMAND = autostart/host
ARGUMENTS = $TEMPLATE
ARGUMENTS_STDIN = yes
RESOURCE = HOST
STATE = MONITORED
```

Similarly for the VM hook, the `autostart-vm.tmpl` definition file will be as follows:

```default
NAME = autostart-vm
TYPE = state
COMMAND = autostart/vm
ARGUMENTS = $TEMPLATE
ARGUMENTS_STDIN = yes
RESOURCE = VM
STATE = POWEROFF
LCM_STATE = LCM_INIT
ON = CUSTOM
```

Now you can create the hooks using these two files:

```default
$ onehook create autostart-host.tmpl
$ onehook create autostart-vm.tmpl
```

{{< alert title="Note" type="info" >}}
Note that any command can be specified in `COMMAND`, for debugging (`COMMAND="/usr/bin/echo"`) can be very helpful.{{< /alert >}} 

<a id="hook-manager-events"></a>

## Hook Manager Events

The Hook Manager publishes the OpenNebula events over a [ZeroMQ publisher socket](http://zguide.zeromq.org/page:all#Getting-the-Message-Out). This can be used for developing custom components that subscribe to specific events to perform custom actions.

### Hook Manager Messages

The Hook Manager sends two different types of messages:

> - **EVENT** messages: represent an OpenNebula event, which could potentially trigger a hook if the Hook Execution Manager is subscribed to it.
> - **RETRY** messages: represent a retry action of a given hook execution. These event messages are specific to the Hook Execution Manager.

Both messages have a **key** that can be used by the subscriber to receive messages related to a specific event class; and a **content** that contains the information related to the event **encoded in base64**.

#### Event Messages Format

There are two different types of EVENT messages, representing API and state events. The key format for both types are listed below:

| EVENT            | Key format                                                                                                                                                         |
|------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| API              | `EVENT API <API_CALL> <SUCCESS>` (e.g. `EVENT API one.vm.allocate 1` or `Key: EVENT API one.hook.info 0`)                                                          |
| STATE (HOST)     | `EVENT STATE HOST/<STATE>/` (e.g. `EVENT STATE HOST/INIT/`)<br/><br/>`EVENT HOST <HOST_ID>/<STATE>/` (e.g. `EVENT HOST 0/INIT/`)                                   |
| STATE (VM)       | `EVENT STATE VM/<STATE>/<LCM_STATE>` (e.g. `EVENT STATE VM/PENDING/LCM_INIT`)<br/><br/>`EVENT VM <VM_ID>/<STATE>/<LCM_STATE>` (e.g. `EVENT VM 0/PENDING/LCM_INIT`) |
| CHANGE (SERVICE) | `EVENT SERVICE SERVICE_ID` (e.g. `EVENT SERVICE 0`)                                                                                                                |

Keys are used to subscribe to specific events. Note also that you do not need to specify the whole key, for example `EVENT STATE HOST/ERROR/` will subscribe for state changes to `ERROR` on the Hosts, while `EVENT STATE HOST/` will subscribe for all state changes of the Hosts.

The content of an event message is an XML document containing information related to the event. The XSD representing this content is available [here](https://github.com/OpenNebula/one/tree/master/share/doc/xsd).

#### Retry Messages Format

The key format of the retry messages is just the word `RETRY`, no more info is needed in the key. The retry messages content is an XML file with information about the execution to retry. The XSD representing this content is available [here](https://github.com/OpenNebula/one/tree/master/share/doc/xsd).

### Subscriber Script Example

Below is an example of a script which retrieves all the event messages and prints their key and their content:

```default
#!/usr/bin/ruby

require 'ffi-rzmq'
require 'base64'

@context    = ZMQ::Context.new(1)
@subscriber = @context.socket(ZMQ::SUB)

@subscriber.setsockopt(ZMQ::SUBSCRIBE, "EVENT")
@subscriber.connect("tcp://localhost:2101")

key = ''
content = ''

loop do
    @subscriber.recv_string(key)
    @subscriber.recv_string(content)

    puts "Key: #{key}\nContent: #{Base64.decode64(content)}"
    puts "\n===================================================================\n"
end
```

{{< alert title="Note" type="info" >}}
Note that the key and the content are read separately as [ZeroMQ envelopes](http://zguide.zeromq.org/page:all#Pub-Sub-Message-Envelopes) are used.{{< /alert >}} 
